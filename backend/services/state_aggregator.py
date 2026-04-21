from __future__ import annotations
from datetime import datetime, timezone
from backend.models.timing_state import TimingState, SessionInfo, DriverRow
from backend.models.raw_event import RawTimingEvent


class StateAggregator:
    """Accumulates RawTimingEvents and produces a TimingState snapshot."""

    def __init__(self) -> None:
        self._drivers: dict[int, DriverRow] = {}
        self._session: SessionInfo | None = None

    def process(self, event: RawTimingEvent) -> None:
        pass  # TODO Fase 1

    def snapshot(self) -> TimingState | None:
        if self._session is None:
            return None
        drivers = sorted(self._drivers.values(), key=lambda d: d.position)
        return TimingState(
            timestamp=datetime.now(timezone.utc),
            session=self._session,
            drivers=drivers,
        )
