from __future__ import annotations

"""OpenF1 polling service for Phase 1 live timing.

Responsibilities:
- Detect the most recent live/ongoing session for the current year.
- Emit session_init and driver_init events once on startup.
- Poll OpenF1 every (1 / ws_rate_limit_hz) seconds for position, intervals,
  laps and stints, emitting the appropriate RawTimingEvent to StateAggregator.
- Maintain per-driver lap cursors so lap_completed is never emitted twice.
"""

import asyncio
import logging
from datetime import datetime, timezone

from backend.config import settings
from backend.ingestors.openf1_client import (
    get_sessions,
    get_drivers,
    get_intervals,
    get_laps,
    get_position,
    get_stints,
)
from backend.models.raw_event import RawTimingEvent
from backend.services.state_aggregator import StateAggregator

logger = logging.getLogger(__name__)

# How long to wait before retrying when no session is found (seconds)
_NO_SESSION_RETRY_INTERVAL = 30.0


def _make_event(
    event_type: str,
    session_key: int,
    payload: dict,
    driver_number: int | None = None,
) -> RawTimingEvent:
    return RawTimingEvent(
        source="openf1",
        event_type=event_type,
        session_key=session_key,
        driver_number=driver_number,
        timestamp=datetime.now(timezone.utc),
        payload=payload,
    )


async def _pick_session(year: int) -> dict | None:
    """Return the most recent session for the given year, or None."""
    try:
        sessions = await get_sessions(year)
    except Exception:
        logger.exception("Failed to fetch sessions for year=%s", year)
        return None

    if not sessions:
        return None

    # Prefer the session whose date_start is closest to now from the past.
    # OpenF1 includes sessions for the whole calendar year; we want the
    # latest one that has already started.
    now_str = datetime.now(timezone.utc).isoformat()

    started = [s for s in sessions if s.get("date_start", "") <= now_str]
    if not started:
        # Fallback: just the latest by date_start regardless
        started = sessions

    started.sort(key=lambda s: s.get("date_start", ""), reverse=True)
    return started[0]


async def _init_session(
    aggregator: StateAggregator, session: dict
) -> int:
    """Emit session_init and driver_init events. Returns session_key."""
    session_key: int = session["session_key"]

    await aggregator.process(
        _make_event(
            "session_init",
            session_key,
            {
                "session_key": session_key,
                "session_name": session.get("session_name", ""),
                "circuit_short_name": (
                    session.get("circuit_short_name")
                    or session.get("location", "")
                ),
                "total_laps": session.get("total_laps"),
                "track_status": "green",
            },
        )
    )

    try:
        drivers = await get_drivers(session_key)
    except Exception:
        logger.exception("Failed to fetch drivers for session_key=%s", session_key)
        drivers = []

    for d in drivers:
        num = d.get("driver_number")
        if num is None:
            continue
        await aggregator.process(
            _make_event(
                "driver_init",
                session_key,
                {
                    "driver_number": int(num),
                    "name_acronym": d.get("name_acronym", str(num)),
                    "team_name": d.get("team_name", ""),
                    "team_colour": d.get("team_colour", "").lstrip("#"),
                    "headshot_url": d.get("headshot_url"),
                },
                driver_number=int(num),
            )
        )

    logger.info(
        "Session ready: key=%s name=%s drivers=%s",
        session_key,
        session.get("session_name"),
        len(drivers),
    )
    return session_key


async def _poll_once(
    aggregator: StateAggregator,
    session_key: int,
    lap_cursor: dict[int, int],
) -> bool:
    """Fetch the latest data from OpenF1 and push events to the aggregator.

    Returns True if at least one new lap was processed this cycle.
    """

    # --- Positions ---
    try:
        positions = await get_position(session_key)
        # OpenF1 returns one entry per driver per timestamp; take the latest per driver.
        latest_pos: dict[int, dict] = {}
        for entry in positions:
            num = entry.get("driver_number")
            if num is None:
                continue
            num = int(num)
            existing = latest_pos.get(num)
            if existing is None or entry.get("date", "") >= existing.get("date", ""):
                latest_pos[num] = entry

        for num, entry in latest_pos.items():
            pos = entry.get("position")
            if pos is not None:
                await aggregator.process(
                    _make_event(
                        "position_update",
                        session_key,
                        {"driver_number": num, "position": int(pos)},
                        driver_number=num,
                    )
                )
    except Exception:
        logger.warning("Failed to fetch positions for session_key=%s", session_key)

    # --- Intervals ---
    try:
        intervals = await get_intervals(session_key)
        # Latest entry per driver
        latest_interval: dict[int, dict] = {}
        for entry in intervals:
            num = entry.get("driver_number")
            if num is None:
                continue
            num = int(num)
            existing = latest_interval.get(num)
            if existing is None or entry.get("date", "") >= existing.get("date", ""):
                latest_interval[num] = entry

        for num, entry in latest_interval.items():
            await aggregator.process(
                _make_event(
                    "interval_update",
                    session_key,
                    {
                        "driver_number": num,
                        "gap_to_leader": entry.get("gap_to_leader"),
                        "interval": entry.get("interval"),
                    },
                    driver_number=num,
                )
            )
    except Exception:
        logger.warning("Failed to fetch intervals for session_key=%s", session_key)

    # --- Laps ---
    any_new_lap = False
    try:
        laps = await get_laps(session_key)
        # Group by driver, then emit only laps newer than cursor
        laps_by_driver: dict[int, list[dict]] = {}
        for lap in laps:
            num = lap.get("driver_number")
            if num is None:
                continue
            num = int(num)
            laps_by_driver.setdefault(num, []).append(lap)

        for num, driver_laps in laps_by_driver.items():
            # Sort ascending by lap_number so we emit in order
            driver_laps.sort(key=lambda l: l.get("lap_number") or 0)
            seen_laps: set[int] = set()  # deduplication within this poll cycle
            last_seen = lap_cursor.get(num, 0)
            for lap in driver_laps:
                lap_num = lap.get("lap_number")
                if lap_num is None or lap_num <= last_seen or lap_num in seen_laps:
                    continue
                seen_laps.add(lap_num)
                duration = lap.get("lap_duration")
                # Skip laps without a recorded time (could be current in-progress lap)
                if duration is None:
                    continue
                await aggregator.process(
                    _make_event(
                        "lap_completed",
                        session_key,
                        {
                            "driver_number": num,
                            "lap_number": int(lap_num),
                            "lap_duration": float(duration),
                            "sector_1": lap.get("duration_sector_1"),
                            "sector_2": lap.get("duration_sector_2"),
                            "sector_3": lap.get("duration_sector_3"),
                        },
                        driver_number=num,
                    )
                )
                lap_cursor[num] = int(lap_num)
                any_new_lap = True
    except Exception:
        logger.warning("Failed to fetch laps for session_key=%s", session_key)

    # --- Stints ---
    try:
        stints = await get_stints(session_key)
        # Only care about the active stint (lap_end is None)
        active_stints: dict[int, dict] = {}
        for stint in stints:
            num = stint.get("driver_number")
            if num is None:
                continue
            num = int(num)
            if stint.get("lap_end") is None:
                active_stints[num] = stint

        for num, stint in active_stints.items():
            tyre_age = stint.get("tyre_age_at_start") or 0
            lap_start = stint.get("lap_start") or 0
            # tyre_life = laps completed on this set so far (approximate)
            # We don't have the current lap from stints alone; use lap_cursor as proxy
            laps_on_tyre = lap_cursor.get(num, 0) - int(lap_start) + int(tyre_age)
            await aggregator.process(
                _make_event(
                    "stint_update",
                    session_key,
                    {
                        "driver_number": num,
                        "compound": stint.get("compound", ""),
                        "tyre_life": max(0, laps_on_tyre),
                        "is_fresh_tyre": stint.get("is_fresh_tyre", True),
                    },
                    driver_number=num,
                )
            )
    except Exception:
        logger.warning("Failed to fetch stints for session_key=%s", session_key)

    return any_new_lap


async def start_openf1_poller(aggregator: StateAggregator) -> None:
    """Entry point: detect session, initialise, then poll in a tight loop."""
    poll_interval = 1.0 / settings.ws_rate_limit_hz
    year = datetime.now(timezone.utc).year

    session_key: int | None = None
    lap_cursor: dict[int, int] = {}
    stale_polls: int = 0

    while True:
        # (Re-)detect session if we don't have one yet
        if session_key is None:
            session = await _pick_session(year)
            if session is None:
                logger.info(
                    "No session found for year=%s. Retrying in %ss.",
                    year,
                    _NO_SESSION_RETRY_INTERVAL,
                )
                await asyncio.sleep(_NO_SESSION_RETRY_INTERVAL)
                continue

            session_key = await _init_session(aggregator, session)
            lap_cursor = {}
            stale_polls = 0

        try:
            new_lap_processed = await _poll_once(aggregator, session_key, lap_cursor)
        except Exception:
            logger.exception(
                "Unexpected error in poll cycle for session_key=%s", session_key
            )
            new_lap_processed = False

        if new_lap_processed:
            stale_polls = 0
        else:
            stale_polls += 1

        if stale_polls >= 60:
            logger.info(
                "Session %s stale for %s polls — re-detecting session.",
                session_key,
                stale_polls,
            )
            session_key = None

        await asyncio.sleep(poll_interval)
