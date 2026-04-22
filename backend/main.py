from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.db.database import init_db
from backend.routers import sessions, websocket as ws_router
from backend.routers.websocket import broadcast_loop, manager
from backend.services.state_aggregator import StateAggregator
from backend.services.openf1_poller import start_openf1_poller
from backend.ingestors.openf1_client import close_client

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)-8s %(name)s — %(message)s",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup ---
    await init_db()

    aggregator = StateAggregator()
    # Make the aggregator available to any router that needs it
    app.state.aggregator = aggregator

    # Start broadcast loop (single shared task for all WS connections)
    broadcast_task = asyncio.create_task(
        broadcast_loop(aggregator, manager, settings.ws_rate_limit_hz),
        name="broadcast_loop",
    )

    # Start OpenF1 polling (updates aggregator state)
    poller_task = asyncio.create_task(
        start_openf1_poller(aggregator),
        name="openf1_poller",
    )

    logger.info(
        "F1 Timing backend started — broadcast@%.1fHz, poller@%.1fs",
        settings.ws_rate_limit_hz,
        settings.openf1_poll_interval_s,
    )

    yield

    # --- Shutdown ---
    poller_task.cancel()
    broadcast_task.cancel()
    try:
        await asyncio.gather(poller_task, broadcast_task, return_exceptions=True)
    except Exception:
        pass
    await close_client()
    logger.info("F1 Timing backend shut down cleanly.")


app = FastAPI(title="F1 Live Timing API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sessions.router)
app.include_router(ws_router.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
