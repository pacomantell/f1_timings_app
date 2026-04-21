from __future__ import annotations
import logging
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import fastf1
import pandas as pd

logger = logging.getLogger(__name__)

fastf1.Cache.enable_cache("fastf1_cache")


@dataclass
class ReplayEvent:
    """Un evento puntual en la línea de tiempo de una sesión."""
    offset_ms: int          # milisegundos desde el inicio de la sesión
    event_type: str         # "lap_completed" | "pit_in" | "pit_out"
    driver_number: int
    payload: dict[str, Any]


def _td_to_ms(td: Any) -> int | None:
    if pd.isna(td):
        return None
    if isinstance(td, timedelta):
        return int(td.total_seconds() * 1000)
    return None


def load_session(year: int, event: str | int, session_name: str) -> list[ReplayEvent]:
    """
    Carga una sesión histórica con FastF1 y la convierte en una lista
    de ReplayEvents ordenados por offset_ms.

    Cobertura: 2018–presente. Primera llamada descarga ~50–150 MB a fastf1_cache/.

    Args:
        year: temporada F1, ej: 2019
        event: nombre del GP o número de ronda, ej: "Monaco" o 8
        session_name: "R" | "Q" | "FP1" | "FP2" | "FP3" | "SQ"
    """
    logger.info("Loading session %d %s %s via FastF1…", year, event, session_name)

    session = fastf1.get_session(year, event, session_name)
    session.load(telemetry=False, weather=False, messages=False)

    laps: pd.DataFrame = session.laps
    if laps.empty:
        logger.warning("No lap data for %d %s %s", year, event, session_name)
        return []

    events: list[ReplayEvent] = []

    for _, lap in laps.iterrows():
        driver_num = int(lap["DriverNumber"]) if not pd.isna(lap["DriverNumber"]) else None
        if driver_num is None:
            continue

        lap_start_offset = _td_to_ms(lap["LapStartTime"])
        if lap_start_offset is None:
            continue

        lap_time_ms = _td_to_ms(lap["LapTime"])
        if lap_time_ms is not None:
            events.append(ReplayEvent(
                offset_ms=lap_start_offset + lap_time_ms,
                event_type="lap_completed",
                driver_number=driver_num,
                payload={
                    "lap_number": int(lap["LapNumber"]) if not pd.isna(lap["LapNumber"]) else None,
                    "lap_time_ms": lap_time_ms,
                    "sector1_ms": _td_to_ms(lap["Sector1Time"]),
                    "sector2_ms": _td_to_ms(lap["Sector2Time"]),
                    "sector3_ms": _td_to_ms(lap["Sector3Time"]),
                    "position": int(lap["Position"]) if not pd.isna(lap["Position"]) else None,
                    "compound": str(lap["Compound"]) if not pd.isna(lap["Compound"]) else None,
                    "tyre_laps": int(lap["TyreLife"]) if not pd.isna(lap["TyreLife"]) else None,
                    "is_personal_best": bool(lap["IsPersonalBest"]) if not pd.isna(lap["IsPersonalBest"]) else False,
                    "track_status": str(lap["TrackStatus"]) if not pd.isna(lap["TrackStatus"]) else "1",
                },
            ))

        pit_in_ms = _td_to_ms(lap["PitInTime"])
        if pit_in_ms is not None:
            events.append(ReplayEvent(
                offset_ms=pit_in_ms,
                event_type="pit_in",
                driver_number=driver_num,
                payload={"lap_number": int(lap["LapNumber"]) if not pd.isna(lap["LapNumber"]) else None},
            ))

        pit_out_ms = _td_to_ms(lap["PitOutTime"])
        if pit_out_ms is not None:
            events.append(ReplayEvent(
                offset_ms=pit_out_ms,
                event_type="pit_out",
                driver_number=driver_num,
                payload={
                    "lap_number": int(lap["LapNumber"]) if not pd.isna(lap["LapNumber"]) else None,
                    "compound": str(lap["Compound"]) if not pd.isna(lap["Compound"]) else None,
                },
            ))

    events.sort(key=lambda e: e.offset_ms)
    logger.info(
        "Loaded %d events from %d %s %s (%.1f min)",
        len(events), year, event, session_name,
        (events[-1].offset_ms / 60_000) if events else 0,
    )
    return events


def get_driver_info(year: int, event: str | int, session_name: str) -> list[dict]:
    """Carga la lista de pilotos de la sesión (nombre, equipo, número, color)."""
    session = fastf1.get_session(year, event, session_name)
    session.load(laps=False, telemetry=False, weather=False, messages=False)

    drivers = []
    for drv in session.drivers:
        info = session.get_driver(drv)
        drivers.append({
            "driver_number": int(info["DriverNumber"]),
            "name_acronym": info["Abbreviation"],
            "full_name": info["FullName"],
            "team_name": info["TeamName"],
            "team_colour": info["TeamColor"] or "FFFFFF",
        })
    return drivers
