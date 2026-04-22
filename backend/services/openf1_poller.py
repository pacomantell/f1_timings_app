from __future__ import annotations

"""OpenF1 polling service for Phase 1 live timing.

Responsibilities:
- Detect the most recent live/ongoing session for the current year.
- Emit session_init and driver_init events once on startup.
- Poll OpenF1 every openf1_poll_interval_s seconds for position, intervals,
  laps and stints, emitting the appropriate RawTimingEvent to StateAggregator.
- Maintain per-driver lap cursors so lap_completed is never emitted twice.
- Handle 404 (no data yet) gracefully — returns [] without retrying.
- Handle 429 (rate limited) by pausing all polling for Retry-After seconds.
"""

import asyncio
import logging
from datetime import datetime, timezone

from backend.config import settings
from backend.ingestors.openf1_client import (
    RateLimitError,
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
    """Return the most recent active or imminent session, or None.

    A session is considered active if it started in the last 6 hours
    (covers the longest race/qualifying). Sessions that ended more than
    6 hours ago are skipped so we don't hammer dead endpoints.
    """
    try:
        sessions = await get_sessions(year)
    except Exception:
        logger.exception("Failed to fetch sessions for year=%s", year)
        return None

    if not sessions:
        return None

    now = datetime.now(timezone.utc)
    now_str = now.isoformat()

    started = [s for s in sessions if s.get("date_start", "") <= now_str]
    if not started:
        started = sessions

    started.sort(key=lambda s: s.get("date_start", ""), reverse=True)
    best = started[0]

    # If the most recent session started more than 6 hours ago and has no
    # date_end (or date_end is in the past), treat it as finished — no live data.
    date_start_str = best.get("date_start", "")
    if date_start_str:
        try:
            from datetime import timedelta
            date_start = datetime.fromisoformat(date_start_str.replace("Z", "+00:00"))
            if (now - date_start) > timedelta(hours=6):
                logger.info(
                    "Most recent session key=%s started >6h ago (%s) — no live data expected.",
                    best.get("session_key"),
                    date_start_str,
                )
                return None
        except ValueError:
            pass

    return best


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


_INTER_REQUEST_DELAY = 0.2  # seconds between consecutive endpoint calls


async def _poll_once(
    aggregator: StateAggregator,
    session_key: int,
    lap_cursor: dict[int, int],
    date_cursors: dict[str, str],
) -> bool:
    """Fetch the latest data from OpenF1 and push events to the aggregator.

    Returns True if at least one new event was processed this cycle.
    date_cursors tracks the latest 'date' seen per endpoint to filter incremental data.
    """
    any_new = False

    # --- Positions ---
    try:
        positions = await get_position(session_key, date_after=date_cursors.get("position"))
        latest_pos: dict[int, dict] = {}
        for entry in positions:
            num = entry.get("driver_number")
            if num is None:
                continue
            num = int(num)
            existing = latest_pos.get(num)
            if existing is None or entry.get("date", "") >= existing.get("date", ""):
                latest_pos[num] = entry
            # Track the latest date seen for incremental polling
            entry_date = entry.get("date", "")
            if entry_date > date_cursors.get("position", ""):
                date_cursors["position"] = entry_date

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
                any_new = True
    except RateLimitError:
        raise
    except Exception:
        logger.warning("Failed to fetch positions for session_key=%s", session_key)

    await asyncio.sleep(_INTER_REQUEST_DELAY)

    # --- Intervals ---
    try:
        intervals = await get_intervals(session_key, date_after=date_cursors.get("intervals"))
        latest_interval: dict[int, dict] = {}
        for entry in intervals:
            num = entry.get("driver_number")
            if num is None:
                continue
            num = int(num)
            existing = latest_interval.get(num)
            if existing is None or entry.get("date", "") >= existing.get("date", ""):
                latest_interval[num] = entry
            entry_date = entry.get("date", "")
            if entry_date > date_cursors.get("intervals", ""):
                date_cursors["intervals"] = entry_date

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
            any_new = True
    except RateLimitError:
        raise
    except Exception:
        logger.warning("Failed to fetch intervals for session_key=%s", session_key)

    await asyncio.sleep(_INTER_REQUEST_DELAY)

    # --- Laps ---
    try:
        laps = await get_laps(session_key, date_after=date_cursors.get("laps"))
        laps_by_driver: dict[int, list[dict]] = {}
        for lap in laps:
            num = lap.get("driver_number")
            if num is None:
                continue
            num = int(num)
            laps_by_driver.setdefault(num, []).append(lap)
            lap_date = lap.get("date_start", "")
            if lap_date > date_cursors.get("laps", ""):
                date_cursors["laps"] = lap_date

        for num, driver_laps in laps_by_driver.items():
            driver_laps.sort(key=lambda l: l.get("lap_number") or 0)
            seen_laps: set[int] = set()
            last_seen = lap_cursor.get(num, 0)
            for lap in driver_laps:
                lap_num = lap.get("lap_number")
                if lap_num is None or lap_num <= last_seen or lap_num in seen_laps:
                    continue
                seen_laps.add(lap_num)
                duration = lap.get("lap_duration")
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
                any_new = True
    except RateLimitError:
        raise
    except Exception:
        logger.warning("Failed to fetch laps for session_key=%s", session_key)

    await asyncio.sleep(_INTER_REQUEST_DELAY)

    # --- Stints ---
    try:
        stints = await get_stints(session_key)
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
            any_new = True
    except RateLimitError:
        raise
    except Exception:
        logger.warning("Failed to fetch stints for session_key=%s", session_key)

    return any_new


async def start_openf1_poller(aggregator: StateAggregator) -> None:
    """Entry point: detect session, initialise, then poll in a loop."""
    poll_interval = settings.openf1_poll_interval_s
    year = datetime.now(timezone.utc).year

    session_key: int | None = None
    lap_cursor: dict[int, int] = {}
    date_cursors: dict[str, str] = {}
    stale_polls: int = 0

    while True:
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
            date_cursors = {}
            stale_polls = 0

        try:
            any_new = await _poll_once(aggregator, session_key, lap_cursor, date_cursors)
        except RateLimitError as e:
            logger.warning("Rate limited — pausing poller for %.0fs", e.retry_after)
            await asyncio.sleep(e.retry_after)
            continue
        except Exception:
            logger.exception(
                "Unexpected error in poll cycle for session_key=%s", session_key
            )
            any_new = False

        if any_new:
            stale_polls = 0
        else:
            stale_polls += 1

        # After 60 empty polls (~5 min at 5s interval) assume session ended
        if stale_polls >= 60:
            logger.info(
                "Session %s stale for %s polls — re-detecting session.",
                session_key,
                stale_polls,
            )
            session_key = None

        await asyncio.sleep(poll_interval)
