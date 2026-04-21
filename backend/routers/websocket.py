from __future__ import annotations

"""WebSocket hub for live timing.

Architecture:
- ConnectionManager: tracks active WebSocket connections, exposes broadcast().
- broadcast_loop(): runs as a single background asyncio task; calls
  aggregator.snapshot() and pushes JSON to all connected clients at 1 Hz
  (token-bucket via asyncio.sleep).
- ws_live endpoint: accepts new connections and parks in a receive loop so
  FastAPI keeps the connection alive.  The broadcast is driven by the shared
  loop, not per-connection tasks.
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.config import settings

if TYPE_CHECKING:
    from backend.services.state_aggregator import StateAggregator

logger = logging.getLogger(__name__)

router = APIRouter(tags=["ws"])

# ---------------------------------------------------------------------------
# Connection manager
# ---------------------------------------------------------------------------


class ConnectionManager:
    """Manages the set of live WebSocket connections."""

    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.add(ws)
        logger.info("WS connected: total=%s", len(self._connections))

    def disconnect(self, ws: WebSocket) -> None:
        self._connections.discard(ws)
        logger.info("WS disconnected: total=%s", len(self._connections))

    async def broadcast(self, data: str) -> None:
        """Send data to all connected clients; remove dead connections."""
        if not self._connections:
            return

        dead: list[WebSocket] = []
        for ws in list(self._connections):
            try:
                await ws.send_text(data)
            except Exception:
                dead.append(ws)

        for ws in dead:
            self._connections.discard(ws)
            logger.debug("Removed dead WS connection; total=%s", len(self._connections))

    @property
    def count(self) -> int:
        return len(self._connections)


# Module-level singleton used by the router and main.py
manager = ConnectionManager()


# ---------------------------------------------------------------------------
# Broadcast loop (single background task)
# ---------------------------------------------------------------------------


async def broadcast_loop(aggregator: "StateAggregator", mgr: ConnectionManager, hz: float) -> None:
    """Broadcast TimingState at *hz* Hz.  Runs forever as a background task."""
    interval = 1.0 / hz
    heartbeat_interval = 10.0  # seconds between heartbeats when no state
    last_heartbeat = 0.0

    while True:
        loop_start = asyncio.get_event_loop().time()

        if mgr.count > 0:
            state = await aggregator.snapshot()
            if state is not None:
                try:
                    payload = json.dumps(
                        {
                            "msg_type": "timing_state",
                            "payload": state.model_dump(mode="json"),
                        }
                    )
                    await mgr.broadcast(payload)
                except Exception:
                    logger.exception("Error serialising/broadcasting TimingState")
            else:
                # No session yet — send a heartbeat occasionally
                now = asyncio.get_event_loop().time()
                if now - last_heartbeat >= heartbeat_interval:
                    hb = json.dumps(
                        {
                            "msg_type": "heartbeat",
                            "payload": {"ts": datetime.now(timezone.utc).isoformat()},
                        }
                    )
                    await mgr.broadcast(hb)
                    last_heartbeat = now

        elapsed = asyncio.get_event_loop().time() - loop_start
        sleep_for = max(0.0, interval - elapsed)
        await asyncio.sleep(sleep_for)


# ---------------------------------------------------------------------------
# WebSocket endpoint
# ---------------------------------------------------------------------------


@router.websocket("/ws/live")
async def ws_live(websocket: WebSocket) -> None:
    """Accept a client connection and keep it alive until it disconnects.

    The actual data broadcasting is handled by the shared broadcast_loop task
    started in main.py lifespan.
    """
    await manager.connect(websocket)
    try:
        # Park here — receive loop keeps the connection open.
        # We discard any incoming messages (clients send nothing in Phase 1).
        while True:
            try:
                await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
            except asyncio.TimeoutError:
                # No message in 30 s — that's fine, just loop back
                continue
    except WebSocketDisconnect:
        pass
    except Exception:
        logger.debug("ws_live: unexpected error, closing connection", exc_info=True)
    finally:
        manager.disconnect(websocket)
