# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

F1 live timing application (`f1_timings_app`). Repository: https://github.com/pacomantell/f1_timings_app

Real-time F1 timing table (similar to f1-dash.com) with session replay and F1 semaphore countdown. Web app first, Android with home screen widgets as the primary target, iOS future goal.

**Stack:** Python FastAPI (backend) + Flutter (frontend — web, Android, iOS single codebase).

## Agent Architecture

This project uses a multi-agent architecture. Each agent is defined in `.claude/agents/`:

| Agent | File | Responsibility |
|-------|------|----------------|
| `data-agent` | `.claude/agents/data-agent.md` | OpenF1 REST + F1 SignalR data ingestion |
| `backend-agent` | `.claude/agents/backend-agent.md` | FastAPI server, WebSocket hub, replay |
| `frontend-agent` | `.claude/agents/frontend-agent.md` | Flutter app (web, Android, iOS, widgets) |
| `ux-agent` | `.claude/agents/ux-agent.md` | UX/UI mockups, design system, specs |
| `docs-agent` | `.claude/agents/docs-agent.md` | Technical docs — **required before every code commit** |
| `git-agent` | `.claude/agents/git-agent.md` | Commits, branches, pull requests, tags |

## Pre-commit rule

`docs-agent` must run before any commit that adds or modifies code. It updates `docs/` to reflect the current state of the system. See `.claude/agents/git-agent.md` for the full table of which doc file to update for each type of change.

## Branch strategy

- `main` — stable branch, only receives merges from approved PRs
- `feat/phase-0-foundation` — Phase 0: scaffolding, agents, base models
- `feat/timing-table` — Phase 1: live timing web MVP
- `feat/session-replay` — Phase 2: historical session replay
- `feat/signalr-android` — Phase 3: official SignalR + Android APK
- `feat/home-widget` — Phase 4: Android home screen widget

## Commit conventions

```
<type>(<scope>): <description>
```

Types: `feat | fix | chore | docs | test | refactor | style`  
Scopes: `data | backend | frontend | widget | ux | infra | agents`

## Commands

```bash
# Backend
cd backend && pip install -r requirements.txt
uvicorn main:app --reload           # dev server on :8000

# Frontend
cd frontend && flutter pub get
flutter run -d chrome               # web (default WS: ws://localhost:8000/ws/live)
flutter run -d chrome --dart-define WS_URL=ws://host:8000/ws/live  # override WS
flutter build apk --release         # Android APK

# Flutter code generation (run after editing any model with @freezed or @riverpod)
cd frontend && dart run build_runner build --delete-conflicting-outputs

# PoC scripts — verify data sources before implementing ingestors
PYTHONUTF8=1 python scripts/poc_openf1.py    # OpenF1 REST API (needs internet)
PYTHONUTF8=1 python scripts/poc_fastf1.py    # FastF1 historical (first run: 1-2 min download)
python scripts/poc_signalr.py                # SignalR (only works during a live session)

# Both servers (two terminals)
# Terminal 1: cd backend && uvicorn main:app --reload
# Terminal 2: cd frontend && flutter run -d chrome
```

## Architecture

### Data flow (Phase 1 target)

```
OpenF1 REST (polling 1 Hz)
    ↓ openf1_client.py — normalize to RawTimingEvent
StateAggregator.process(event) — accumulates DriverRow per driver in memory
StateAggregator.snapshot() → TimingState (sorted by position)
    ↓ WebSocket hub — broadcast at 1 Hz (token bucket)
ws://localhost:8000/ws/live  →  JSON-serialized TimingState
    ↓ Flutter timingSocketProvider (StreamProvider)
driverRowProvider.family(driverNumber) — per-driver selective rebuild
DriverRow widget
```

### Central data contract

`backend/models/timing_state.py` is the single source of truth. `frontend/lib/models/timing_state.dart` mirrors it with `@freezed`. Any model change must be made in both files.

Key types:
- `TimingState` — top-level object broadcast over WebSocket
- `DriverRow` — one entry per driver (position, gaps, sectors, compound, DRS…)
- `SectorTime` — value + status (`"purple" | "green" | "yellow" | "white" | "none"`)
- `SessionInfo` — session metadata + track status
- `RawTimingEvent` (`backend/models/raw_event.py`) — internal event bus between ingestors and `StateAggregator`

Dart field names are camelCase mirrors of Python snake_case (`gap_to_leader` → `gapToLeader`).

### Three ingestion sources

| Source | File | Coverage | Phase |
|--------|------|----------|-------|
| OpenF1 REST | `backend/ingestors/openf1_client.py` | 2023–present | Phase 1 |
| F1 SignalR | `backend/ingestors/signalr_ingestor.py` | Live sessions | Phase 3 |
| FastF1 historical | `backend/ingestors/replay_ingestor.py` | 2018–present | Phase 2 |

### Database

SQLite (`f1_timing.db`) with WAL mode. Schema in `backend/db/tables.sql`:
- `sessions` — session metadata
- `replay_events` — serialized events for replay, indexed by `(session_key, event_offset_ms)`

### Frontend state management

Riverpod 2.x with three layers:
1. `timingSocketProvider` — raw WebSocket stream (connects on first watch, closes on dispose)
2. `timingStateProvider` — re-exported `StreamProvider<TimingState>`
3. `driverRowProvider.family(driverNumber)` — per-driver extraction to minimize rebuilds

### Backend config

`backend/config.py` loads from `.env` if present. Defaults:
- `openf1_base_url`: `https://api.openf1.org/v1`
- `ws_rate_limit_hz`: `1.0`
- `sqlite_db_path`: `f1_timing.db`
- `log_level`: `INFO`

## Implementation Plan

Full plan at: `.claude/plans/quiero-implementar-una-app-iridescent-emerson.md`

Phases:
- **Phase 0** (done): Scaffolding + data pipeline PoC
- **Phase 1** (current branch): Live timing web MVP (20-driver table, sector colors)
- **Phase 2**: Session replay + semaphore countdown
- **Phase 3**: Official F1 SignalR + Android APK
- **Phase 4**: Android home screen widget
- **Phase 5**: Track map, head-to-head, iOS
