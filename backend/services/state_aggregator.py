from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from backend.models.timing_state import DriverRow, SessionInfo, SectorTime, TimingState
from backend.models.raw_event import RawTimingEvent

logger = logging.getLogger(__name__)

_VALID_COMPOUNDS = {"SOFT", "MEDIUM", "HARD", "INTERMEDIATE", "WET"}


class StateAggregator:
    """Accumulates RawTimingEvents and produces a TimingState snapshot.

    Thread safety: all mutations go through asyncio.Lock so the polling task
    and the broadcast task can run concurrently without data races.
    """

    def __init__(self) -> None:
        self._drivers: dict[int, DriverRow] = {}
        self._session: SessionInfo | None = None
        self._lock: asyncio.Lock = asyncio.Lock()

        # Per-driver, per-sector personal bests: {driver_number: {1: float, 2: float, 3: float}}
        self._personal_best_sectors: dict[int, dict[int, float]] = {}

        # Session-best sector times: {1: float, 2: float, 3: float}
        self._session_best_sectors: dict[int, float] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def process(self, event: RawTimingEvent) -> None:
        async with self._lock:
            try:
                self._handle(event)
            except Exception:
                logger.exception("StateAggregator.process error for event_type=%s", event.event_type)

    async def snapshot(self) -> TimingState | None:
        async with self._lock:
            return self._snapshot_unlocked()

    # ------------------------------------------------------------------
    # Internal helpers (called with lock held)
    # ------------------------------------------------------------------

    def _snapshot_unlocked(self) -> TimingState | None:
        if self._session is None:
            return None
        drivers = sorted(
            self._drivers.values(),
            key=lambda d: d.position if d.position > 0 else 99,
        )
        return TimingState(
            timestamp=datetime.now(timezone.utc),
            session=self._session,
            drivers=drivers,
        )

    def _handle(self, event: RawTimingEvent) -> None:
        t = event.event_type
        p = event.payload

        if t == "session_init":
            self._handle_session_init(p)
        elif t == "driver_init":
            self._handle_driver_init(p)
        elif t == "position_update":
            self._handle_position_update(p)
        elif t == "interval_update":
            self._handle_interval_update(p)
        elif t == "lap_completed":
            self._handle_lap_completed(p)
        elif t == "stint_update":
            self._handle_stint_update(p)
        else:
            logger.debug("StateAggregator: unknown event_type=%s", t)

    def _handle_session_init(self, p: dict) -> None:
        self._session = SessionInfo(
            session_key=p["session_key"],
            session_name=p.get("session_name", ""),
            circuit_short_name=p.get("circuit_short_name", p.get("circuit_name", "")),
            lap_number=p.get("lap_number"),
            total_laps=p.get("total_laps"),
            track_status=p.get("track_status", "green"),
        )
        logger.info(
            "Session initialised: key=%s name=%s circuit=%s",
            self._session.session_key,
            self._session.session_name,
            self._session.circuit_short_name,
        )

    def _handle_driver_init(self, p: dict) -> None:
        num = int(p["driver_number"])
        if num in self._drivers:
            # Update metadata fields only; preserve runtime state
            existing = self._drivers[num]
            self._drivers[num] = existing.model_copy(
                update={
                    "name_acronym": p.get("name_acronym", existing.name_acronym),
                    "team_name": p.get("team_name", existing.team_name),
                    "team_colour": p.get("team_colour", existing.team_colour),
                    "headshot_url": p.get("headshot_url", existing.headshot_url),
                }
            )
        else:
            self._drivers[num] = DriverRow(
                driver_number=num,
                position=p.get("position", 0),
                name_acronym=p.get("name_acronym", str(num)),
                team_name=p.get("team_name", ""),
                team_colour=p.get("team_colour", ""),
                headshot_url=p.get("headshot_url"),
            )
            self._personal_best_sectors[num] = {}
            logger.debug("Driver init: #%s %s", num, p.get("name_acronym"))

    def _handle_position_update(self, p: dict) -> None:
        num = int(p["driver_number"])
        pos = int(p["position"])
        if num not in self._drivers:
            logger.debug("position_update for unknown driver %s", num)
            return
        self._drivers[num] = self._drivers[num].model_copy(update={"position": pos})

    def _handle_interval_update(self, p: dict) -> None:
        num = int(p["driver_number"])
        if num not in self._drivers:
            logger.debug("interval_update for unknown driver %s", num)
            return

        gap = p.get("gap_to_leader")
        interval = p.get("interval")

        # OpenF1 returns strings like "+1.234" or "1 LAP" or floats
        gap_float = self._parse_time_str(gap)
        interval_float = self._parse_time_str(interval)

        self._drivers[num] = self._drivers[num].model_copy(
            update={"gap_to_leader": gap_float, "interval": interval_float}
        )

    def _handle_lap_completed(self, p: dict) -> None:
        num = int(p["driver_number"])
        if num not in self._drivers:
            logger.debug("lap_completed for unknown driver %s", num)
            return

        lap_duration: float | None = p.get("lap_duration")
        s1: float | None = p.get("sector_1")
        s2: float | None = p.get("sector_2")
        s3: float | None = p.get("sector_3")
        lap_number: int = p.get("lap_number", 0)

        existing = self._drivers[num]

        # Update best lap
        best_lap = existing.best_lap
        is_personal_best_lap = False
        if lap_duration is not None:
            if best_lap is None or lap_duration < best_lap:
                best_lap = lap_duration
                is_personal_best_lap = True

        # Update session lap counter on session
        if self._session is not None and lap_number > (self._session.lap_number or 0):
            self._session = self._session.model_copy(update={"lap_number": lap_number})

        # Before computing new sector statuses, mark old current-lap sectors as "white"
        # (they were green/purple; now the lap is done)
        prev_s1 = SectorTime(value=existing.sector_1.value, status="white") if existing.sector_1.value is not None else SectorTime()
        prev_s2 = SectorTime(value=existing.sector_2.value, status="white") if existing.sector_2.value is not None else SectorTime()
        prev_s3 = SectorTime(value=existing.sector_3.value, status="white") if existing.sector_3.value is not None else SectorTime()

        # Update session bests FIRST so _compute_sector_status sees current values
        # (purple = equals or beats current session best after this lap)
        if s1 is not None and (1 not in self._session_best_sectors or s1 < self._session_best_sectors[1]):
            self._session_best_sectors[1] = s1
        if s2 is not None and (2 not in self._session_best_sectors or s2 < self._session_best_sectors[2]):
            self._session_best_sectors[2] = s2
        if s3 is not None and (3 not in self._session_best_sectors or s3 < self._session_best_sectors[3]):
            self._session_best_sectors[3] = s3

        # Compute sector statuses for the newly completed lap
        new_s1 = self._compute_sector_status(num, 1, s1) if s1 is not None else prev_s1
        new_s2 = self._compute_sector_status(num, 2, s2) if s2 is not None else prev_s2
        new_s3 = self._compute_sector_status(num, 3, s3) if s3 is not None else prev_s3

        # Update personal bests
        pb = self._personal_best_sectors.setdefault(num, {})
        if s1 is not None and (1 not in pb or s1 < pb[1]):
            pb[1] = s1
        if s2 is not None and (2 not in pb or s2 < pb[2]):
            pb[2] = s2
        if s3 is not None and (3 not in pb or s3 < pb[3]):
            pb[3] = s3

        self._drivers[num] = existing.model_copy(
            update={
                "last_lap": lap_duration,
                "best_lap": best_lap,
                "sector_1": new_s1,
                "sector_2": new_s2,
                "sector_3": new_s3,
            }
        )

        logger.debug(
            "lap_completed #%s lap=%s duration=%s s1=%s s2=%s s3=%s",
            num, lap_number, lap_duration, s1, s2, s3,
        )

    def _handle_stint_update(self, p: dict) -> None:
        num = int(p["driver_number"])
        if num not in self._drivers:
            logger.debug("stint_update for unknown driver %s", num)
            return

        compound_raw = p.get("compound", "")
        compound = compound_raw.upper() if compound_raw else None
        if compound not in _VALID_COMPOUNDS:
            compound = None

        tyre_laps = p.get("tyre_life")
        if tyre_laps is not None:
            try:
                tyre_laps = int(tyre_laps)
            except (TypeError, ValueError):
                tyre_laps = None

        self._drivers[num] = self._drivers[num].model_copy(
            update={
                "compound": compound,
                "tyre_laps": tyre_laps,
            }
        )

    # ------------------------------------------------------------------
    # Sector colour logic
    # ------------------------------------------------------------------

    def _compute_sector_status(self, driver_num: int, sector_idx: int, value: float) -> SectorTime:
        """Return a SectorTime with the correct status for the given sector value.

        purple = equals (or beats) the current session best
        green  = personal best but not session best
        yellow = slower than personal best
        """
        session_best = self._session_best_sectors.get(sector_idx)
        personal_best = self._personal_best_sectors.get(driver_num, {}).get(sector_idx)

        if session_best is not None and value <= session_best:
            status = "purple"
        elif personal_best is None or value <= personal_best:
            status = "green"
        else:
            status = "yellow"

        return SectorTime(value=value, status=status)

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_time_str(raw: Any) -> float | None:
        """Parse OpenF1 gap/interval strings to float seconds.

        Examples: "+1.234", "1.234", "1 LAP", None, 1.234 (already float)
        """
        if raw is None:
            return None
        if isinstance(raw, (int, float)):
            return float(raw)
        text = str(raw).strip().lstrip("+")
        # "1 LAP", "2 LAPS" — represent as large sentinel (ignored in display)
        if "LAP" in text.upper():
            return None
        try:
            return float(text)
        except ValueError:
            return None
