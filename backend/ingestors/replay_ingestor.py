from __future__ import annotations
import logging
from backend.ingestors.openf1_client import (
    get_drivers,
    get_intervals,
    get_laps,
    get_stints,
    get_race_control,
    get_position,
)

logger = logging.getLogger(__name__)


async def ingest_session(session_key: int) -> dict:
    """
    Loads all historical data for a session from OpenF1.
    Returns a dict with all event lists. Replay Player (Phase 2) will
    persist these to SQLite and stream them time-dilated.
    """
    logger.info("Ingesting session %d from OpenF1…", session_key)
    drivers = await get_drivers(session_key)
    intervals = await get_intervals(session_key)
    laps = await get_laps(session_key)
    stints = await get_stints(session_key)
    race_control = await get_race_control(session_key)
    positions = await get_position(session_key)

    logger.info(
        "Session %d ingested: %d drivers, %d intervals, %d laps, %d stints, %d rc msgs, %d positions",
        session_key, len(drivers), len(intervals), len(laps), len(stints), len(race_control), len(positions),
    )
    return {
        "drivers": drivers,
        "intervals": intervals,
        "laps": laps,
        "stints": stints,
        "race_control": race_control,
        "positions": positions,
    }
