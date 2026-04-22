from __future__ import annotations
import asyncio
import logging
import time
from typing import Any
import httpx
from backend.config import settings

logger = logging.getLogger(__name__)

_RETRY_DELAYS = (1.0, 2.0, 4.0)  # backoff for transient errors (5xx, network)

_client: httpx.AsyncClient | None = None


def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(timeout=10.0)
    return _client


async def close_client() -> None:
    global _client
    if _client and not _client.is_closed:
        await _client.aclose()
    _client = None


async def _get(path: str, params: dict[str, Any] | None = None) -> list[Any]:
    url = f"{settings.openf1_base_url}{path}"
    client = _get_client()
    for attempt, delay in enumerate(_RETRY_DELAYS, start=1):
        t0 = time.monotonic()
        try:
            resp = await client.get(url, params=params)
            elapsed = (time.monotonic() - t0) * 1000

            # 404 = no data for this session/params — not a transient error
            if resp.status_code == 404:
                logger.debug(
                    "openf1 GET %s params=%s -> 404 (no data) in %.0fms",
                    path, params, elapsed,
                )
                return []

            # 429 = rate limited — raise immediately so caller can back off
            if resp.status_code == 429:
                retry_after = float(resp.headers.get("Retry-After", "60"))
                logger.warning(
                    "openf1 rate limited on %s — backing off %.0fs", path, retry_after
                )
                raise RateLimitError(retry_after)

            resp.raise_for_status()
            logger.info(
                "openf1 GET %s params=%s -> %s in %.0fms",
                path, params, resp.status_code, elapsed,
            )
            return resp.json()

        except RateLimitError:
            raise
        except httpx.HTTPError as exc:
            logger.warning(
                "openf1 attempt %d/%d failed: %s",
                attempt, len(_RETRY_DELAYS), exc,
            )
            if attempt < len(_RETRY_DELAYS):
                await asyncio.sleep(delay)
            else:
                raise

    return []  # unreachable but satisfies type checker


class RateLimitError(Exception):
    def __init__(self, retry_after: float = 60.0) -> None:
        self.retry_after = retry_after
        super().__init__(f"Rate limited — retry after {retry_after}s")


async def get_sessions(year: int) -> list[dict]:
    return await _get("/sessions", {"year": year})


async def get_drivers(session_key: int) -> list[dict]:
    return await _get("/drivers", {"session_key": session_key})


async def get_intervals(session_key: int, date_after: str | None = None) -> list[dict]:
    params: dict[str, Any] = {"session_key": session_key}
    if date_after:
        params["date>"] = date_after
    return await _get("/intervals", params)


async def get_laps(
    session_key: int,
    driver_number: int | None = None,
    date_after: str | None = None,
) -> list[dict]:
    params: dict[str, Any] = {"session_key": session_key}
    if driver_number is not None:
        params["driver_number"] = driver_number
    if date_after:
        params["date_start>"] = date_after
    return await _get("/laps", params)


async def get_stints(session_key: int) -> list[dict]:
    return await _get("/stints", {"session_key": session_key})


async def get_race_control(session_key: int) -> list[dict]:
    return await _get("/race_control", {"session_key": session_key})


async def get_position(session_key: int, date_after: str | None = None) -> list[dict]:
    params: dict[str, Any] = {"session_key": session_key}
    if date_after:
        params["date>"] = date_after
    return await _get("/position", params)
