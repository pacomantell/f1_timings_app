from __future__ import annotations
from datetime import datetime
from typing import Literal
from pydantic import BaseModel


class SectorTime(BaseModel):
    value: float | None = None
    status: Literal["purple", "green", "yellow", "white", "none"] = "none"


class DriverRow(BaseModel):
    driver_number: int
    position: int
    name_acronym: str
    team_name: str
    team_colour: str           # hex sin '#', ej: "3671C6"
    headshot_url: str | None = None
    gap_to_leader: float | None = None
    interval: float | None = None
    last_lap: float | None = None
    best_lap: float | None = None
    sector_1: SectorTime = SectorTime()
    sector_2: SectorTime = SectorTime()
    sector_3: SectorTime = SectorTime()
    compound: Literal["SOFT", "MEDIUM", "HARD", "INTERMEDIATE", "WET"] | None = None
    tyre_laps: int | None = None
    drs_active: bool = False  # updated in Phase 3 (SignalR)
    in_pit: bool = False       # updated in Phase 3 (SignalR)


class SessionInfo(BaseModel):
    session_key: int
    session_name: str
    circuit_short_name: str
    lap_number: int | None = None
    total_laps: int | None = None
    track_status: Literal["green", "yellow", "sc", "vsc", "red", "checkered"] = "green"


class TimingState(BaseModel):
    timestamp: datetime
    session: SessionInfo
    drivers: list[DriverRow]   # sorted by position
    msg_type: Literal["timing_state", "semaphore", "heartbeat"] = "timing_state"
