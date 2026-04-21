from __future__ import annotations
from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel


class RawTimingEvent(BaseModel):
    source: Literal["openf1", "signalr", "replay"]
    event_type: str
    session_key: int
    driver_number: int | None = None
    timestamp: datetime
    payload: dict[str, Any]
