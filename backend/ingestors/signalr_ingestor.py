from __future__ import annotations
import asyncio
import logging
from typing import Callable, Any

logger = logging.getLogger(__name__)


class SignalRIngestor:
    """
    Connects to F1 official SignalR via fastf1.livetiming.
    Phase 0: logs raw messages to stdout.
    Phase 3: normalizes to RawTimingEvent and calls on_event callback.
    """

    def __init__(self, on_event: Callable[[dict[str, Any]], None] | None = None) -> None:
        self._on_event = on_event
        self._running = False

    async def start(self) -> None:
        try:
            from fastf1 import livetiming
        except ImportError:
            logger.error("fastf1 not installed — pip install fastf1")
            return

        self._running = True
        logger.info("SignalRIngestor starting…")

        client = livetiming.SignalRClient(filename=None)

        def _handle(msg: dict) -> None:
            logger.info("signalr msg: %s", msg)
            if self._on_event:
                self._on_event(msg)

        client.start()
        try:
            while self._running:
                await asyncio.sleep(1)
        finally:
            client.stop()
            logger.info("SignalRIngestor stopped")

    def stop(self) -> None:
        self._running = False
