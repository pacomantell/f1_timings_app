from __future__ import annotations
import asyncio
import logging
import time
from typing import Any
import httpx
from backend.config import settings

logger = logging.getLogger(__name__)

_RETRY_DELAYS = (1.0, 2.0, 4.0)  # backoff exponencial, 3 intentos


async def _get(path: str, params: dict[str, Any] | None = None) -> Any:
    url = f"{settings.openf1_base_url}{path}"
    async with httpx.AsyncClient(timeout=10.0) as client:
        for attempt, delay in enumerate(_RETRY_DELAYS, start=1):
            t0 = time.monotonic()
            try:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                elapsed = (time.monotonic() - t0) * 1000
                logger.info(
                    "openf1 GET %s params=%s -> %s in %.0fms",
                    path, params, resp.status_code, elapsed,
                )
                return resp.json()
            except httpx.HTTPError as exc:
                logger.warning(
                    "openf1 attempt %d/%d failed: %s",
                    attempt, len(_RETRY_DELAYS), exc,
                )
                if attempt < len(_RETRY_DELAYS):
                    await asyncio.sleep(delay)
                else:
                    raise


async def get_sessions(year: int) -> list[dict]:
    return await _get("/sessions", {"year": year})


async def get_drivers(session_key: int) -> list[dict]:
    return await _get("/drivers", {"session_key": session_key})


async def get_intervals(session_key: int) -> list[dict]:
    return await _get("/intervals", {"session_key": session_key})


async def get_laps(session_key: int, driver_number: int | None = None) -> list[dict]:
    params: dict[str, Any] = {"session_key": session_key}
    if driver_number is not None:
        params["driver_number"] = driver_number
    return await _get("/laps", params)


async def get_stints(session_key: int) -> list[dict]:
    return await _get("/stints", {"session_key": session_key})


async def get_race_control(session_key: int) -> list[dict]:
    return await _get("/race_control", {"session_key": session_key})


async def get_position(session_key: int) -> list[dict]:
    return await _get("/position", {"session_key": session_key})
