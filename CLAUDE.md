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
- `feat/phase-0-foundation` — current: scaffolding, agents, base models
- `feat/timing-table` — Phase 1: live timing web MVP
- `feat/session-replay` — Phase 2: historical session replay
- `feat/signalr-android` — Phase 3: official SignalR + Android APK
- `feat/home-widget` — Phase 4: Android home screen widget

## Commands

```bash
# Backend
cd backend && pip install -r requirements.txt
uvicorn main:app --reload           # dev server on :8000

# Frontend
cd frontend && flutter pub get
flutter run -d chrome               # web
flutter build apk --release         # Android APK

# Both (two terminals)
# Terminal 1: cd backend && uvicorn main:app --reload
# Terminal 2: cd frontend && flutter run -d chrome
```

## Implementation Plan

Full plan at: `.claude/plans/quiero-implementar-una-app-iridescent-emerson.md`

Phases:
- **Phase 0** (current): Scaffolding + data pipeline PoC
- **Phase 1**: Live timing web MVP (20-driver table, sector colors)
- **Phase 2**: Session replay + semaphore countdown
- **Phase 3**: Official F1 SignalR + Android APK
- **Phase 4**: Android home screen widget
- **Phase 5**: Track map, head-to-head, iOS
