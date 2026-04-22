# Arquitectura del Sistema

## Visión general

App de timing de F1 en tiempo real con replay de sesiones históricas.
Cliente Flutter (web/Android/iOS) conectado a servidor FastAPI via WebSocket.

## Diagrama de componentes

```
┌─────────────────────────────────────────────────────────────┐
│                      CLIENTE Flutter                        │
│                                                             │
│  TimingTableScreen                                          │
│    ├── AppBar: circuit · status dot · session · lap/total   │
│    └── TimingTable                                          │
│         ├── TrackStatusBanner (yellow/SC/VSC/red)           │
│         ├── Header row                                      │
│         └── ListView → DriverRowWidget × 20                 │
│              ├── SectorCell × 3                             │
│              ├── TireBadge                                  │
│              └── DrsIndicator                               │
│                                                             │
│  driverRowProvider.family(driverNumber)  ← selective build  │
│  timingStateProvider (re-export)                            │
│  timingSocketProvider (StreamProvider<TimingState>)         │
│    ├── clean close → reconexión rápida 1s (sin backoff)     │
│    └── error → backoff exponencial 1s→30s                   │
│       │ ws://localhost:8000/ws/live (dev)                   │
│       │ wss://<host>/ws/live  (--dart-define=WS_URL=wss://) │
└───────┼─────────────────────────────────────────────────────┘
        │
        │ JSON envelope {"msg_type":..., "payload":{...}}  1Hz
        │
┌───────┼─────────────────────────────────────────────────────┐
│       │              SERVIDOR FastAPI                        │
│                                                             │
│  ConnectionManager (set de WebSockets)                      │
│  broadcast_loop — tarea asyncio única compartida            │
│       │ 1Hz · heartbeat cada 10s cuando no hay sesión       │
│  StateAggregator (asyncio.Lock)                             │
│    ├── process(RawTimingEvent) — maneja 6 event_types       │
│    └── snapshot() → TimingState ordenado por posición       │
│       ▲                                                     │
│  openf1_poller — tarea asyncio                              │
│    ├── _pick_session() — sesión más reciente del año        │
│    ├── _init_session() → session_init + driver_init         │
│    ├── _poll_once() cada 5s (openf1_poll_interval_s) →bool  │
│    │    position_update · interval_update                   │
│    │    lap_completed · stint_update                        │
│    └── staleness: 60 polls sin vueltas (~5min) → re-detect  │
│                                                             │
│  SQLite (WAL) — sessions + replay_events                    │
│                                                             │
│  [Fase 2] ReplayPlayer ◄─── FastF1 lib (2018+)             │
│  [Fase 3] SignalRIngestor ◄─── livetiming.formula1.com      │
└─────────────────────────────────────────────────────────────┘
        │
        ▼
  api.openf1.org/v1  (2023–hoy, polling ~0.2Hz / 5s)
```

## Estructura de directorios

```
f1_timings_app/
├── backend/
│   ├── main.py                    # FastAPI app, lifespan, CORS, routers
│   ├── config.py                  # Settings via pydantic-settings (.env)
│   ├── models/
│   │   ├── timing_state.py        # Contrato central: TimingState, DriverRow, etc.
│   │   └── raw_event.py           # RawTimingEvent (bus entre ingestores y aggregator)
│   ├── db/
│   │   ├── database.py            # aiosqlite, WAL mode, init_db()
│   │   └── tables.sql             # DDL: sessions, replay_events
│   ├── ingestors/
│   │   ├── openf1_client.py       # HTTP async + backoff (Fase 1, en uso)
│   │   ├── signalr_ingestor.py    # fastf1.livetiming wrapper (Fase 3, stub)
│   │   └── replay_ingestor.py     # Carga masiva histórica vía FastF1 (Fase 2, stub)
│   ├── services/
│   │   ├── state_aggregator.py    # Acumula eventos → produce TimingState (en uso)
│   │   └── openf1_poller.py       # Loop de polling OpenF1 (en uso)
│   └── routers/
│       ├── sessions.py            # GET /api/sessions
│       └── websocket.py           # WS /ws/live + ConnectionManager + broadcast_loop
├── frontend/
│   └── lib/
│       ├── main.dart              # ProviderScope entry point
│       ├── app.dart               # MaterialApp.router + GoRouter
│       ├── core/
│       │   ├── theme/             # AppColors, AppTextStyles, TireColors
│       │   ├── router/            # GoRouter config
│       │   └── websocket/
│       │       └── timing_socket.dart   # timingSocketProvider (backoff 1s→30s)
│       ├── models/
│       │   └── timing_state.dart        # Clases Dart hand-written (sin Freezed)
│       ├── providers/
│       │   └── timing_state_provider.dart  # timingStateProvider + driverRowProvider
│       └── screens/
│           └── timing_table/
│               ├── timing_table_screen.dart  # Scaffold + AppBar condicional
│               ├── timing_table.dart         # Banner + header + ListView
│               ├── driver_row_widget.dart    # ConsumerWidget por piloto
│               ├── sector_cell.dart          # Celda de tiempo de sector con color
│               ├── tire_badge.dart           # Compuesto + vueltas con color Pirelli
│               ├── drs_indicator.dart        # Píldora DRS activo/inactivo
│               └── track_status_banner.dart  # Banner ancho completo (SC/VSC/rojo)
├── scripts/
│   ├── poc_openf1.py              # Verifica conexión OpenF1 REST
│   ├── poc_fastf1.py              # Verifica FastF1 histórico (descarga ~50-150 MB)
│   └── poc_signalr.py             # Verifica SignalR (solo en sesión viva)
├── fastf1_cache/                  # Cache local de FastF1 (generado, no en git)
└── docs/                          # Esta documentación
```

## Flujo de datos (Fase 1 — implementado)

```
api.openf1.org/v1
    │
    ▼ startup: _pick_session() → sesión más reciente del año
openf1_poller._init_session()
    │ emite: session_init + driver_init × 20
    ▼
    ▼ loop cada 5s (openf1_poll_interval_s): _poll_once() → bool
    │   get_position()   → position_update × N   (incremental, date_after cursor)
    │   get_intervals()  → interval_update × N   (incremental, date_after cursor)
    │   get_laps()       → lap_completed × N     (cursor por piloto; dedup intra-ciclo)
    │   get_stints()     → stint_update × N      (solo stint activo, lap_end is None)
    │   devuelve True si al menos un evento nuevo fue procesado
    │
    │   stale_polls++ si False · stale_polls=0 si True
    │   stale_polls ≥ 60 (~5 min) → session_key = None → re-detect sesión
    │
    ▼ normalización a RawTimingEvent(source="openf1", ...)
StateAggregator.process(event)   [asyncio.Lock]
    │  dict[driver_number → DriverRow] en memoria
    │  lógica de color de sector:
    │    purple = ≤ session best · green = personal best · yellow = más lento
    ▼
StateAggregator.snapshot() → TimingState (sorted by position)
    │
    ▼ broadcast_loop — tarea asyncio, cada 1s
ConnectionManager.broadcast(JSON envelope)
    │  {"msg_type": "timing_state", "payload": {...}}
    │  Si no hay sesión: heartbeat cada 10s
    ▼ WebSocket ws://host:8000/ws/live
timingSocketProvider (StreamProvider<TimingState>)
    │  filtra heartbeats
    │  cierre limpio (onDone) → reconexión fija 1s sin incrementar backoff
    │  error de red (onError) → backoff exponencial 1s→2s→…→30s
    ▼
driverRowProvider.family(driverNumber)
    │  extrae una fila del estado global → rebuild selectivo
    ▼
DriverRowWidget (solo reconstruye la fila del piloto que cambia)
```

## Flujo de datos — Replay histórico (Fase 2, pendiente)

```
FastF1.get_session(year, event, session_name)
    │ descarga y cachea datos en fastf1_cache/
    ▼
replay_ingestor.load_session() → list[ReplayEvent]
    │ eventos ordenados por offset_ms
    ▼
ReplayPlayer (Fase 2)
    │ sleep(delta_ms / speed_multiplier) entre eventos
    ▼
WebSocket /ws/replay/{session_key} → cliente Flutter
```

## Cobertura de datos históricos

| Fuente     | Cobertura  | Sector times | Uso en el proyecto         |
|------------|------------|:------------:|----------------------------|
| FastF1     | 2018–hoy   | Sí           | Replay histórico           |
| OpenF1     | 2023–hoy   | Sí           | Live timing (Fase 1)       |
| F1 SignalR | Solo live  | Sí           | Live timing oficial (F3)   |
| Jolpica    | 1996–hoy   | No           | No usado (sin sectores)    |

## Configuración del backend (`backend/config.py`)

Cargada automáticamente desde `.env` si existe. Todas las claves son opcionales con los valores por defecto indicados.

| Variable | Tipo | Default | Descripción |
|----------|------|---------|-------------|
| `openf1_base_url` | str | `https://api.openf1.org/v1` | Base URL de la API OpenF1 |
| `ws_rate_limit_hz` | float | `1.0` | Frecuencia de broadcast WebSocket (Hz) |
| `openf1_poll_interval_s` | float | `5.0` | Intervalo entre ciclos de polling OpenF1 (segundos) |
| `sqlite_db_path` | str | `f1_timing.db` | Ruta al archivo SQLite |
| `log_level` | str | `INFO` | Nivel de logging (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |

## Decisiones de arquitectura

Ver `docs/decisions/` para el razonamiento detrás de las decisiones principales.
