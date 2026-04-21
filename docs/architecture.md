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
│       │                                                     │
│  timingSocketProvider (StreamProvider<TimingState>)         │
│       │ WebSocket ws://localhost:8000/ws/live               │
└───────┼─────────────────────────────────────────────────────┘
        │
        │ JSON (TimingState)  1 msg/segundo
        │
┌───────┼─────────────────────────────────────────────────────┐
│       │              SERVIDOR FastAPI                        │
│                                                             │
│  WebSocket Hub /ws/live                                     │
│       │ 1Hz rate limit (token bucket)                       │
│  StateAggregator  ◄─── RawTimingEvent                       │
│       │                     ▲                               │
│  SQLite (WAL)        ┌──────┴───────┐                       │
│                      │              │                        │
│               OpenF1Client   SignalRIngestor                 │
│               (Fase 1+)      (Fase 3+)                      │
│                                                             │
│  ReplayPlayer ◄─── FastF1 lib (replay histórico 2018+)      │
│  (Fase 2+)         fastf1_cache/ (50–150 MB/sesión)         │
└─────────────────────────────────────────────────────────────┘
        │                      │
        ▼                      ▼
  api.openf1.org/v1    livetiming.formula1.com/signalr
  (2023–hoy)           (solo live)

  FastF1 accede a los streams oficiales de F1 almacenados
  en los servidores de F1 (cobertura 2018–hoy, post-sesión)
```

## Estructura de directorios

```
f1_timings_app/
├── backend/
│   ├── main.py                    # FastAPI app, lifespan, CORS, routers
│   ├── config.py                  # Settings via pydantic-settings
│   ├── models/
│   │   ├── timing_state.py        # Contrato central: TimingState, DriverRow, etc.
│   │   └── raw_event.py           # RawTimingEvent (interfaz entre ingestores y aggregator)
│   ├── db/
│   │   ├── database.py            # aiosqlite, WAL mode, init_db()
│   │   └── tables.sql             # DDL: sessions, replay_events
│   ├── ingestors/
│   │   ├── openf1_client.py       # HTTP async + backoff exponencial
│   │   ├── signalr_ingestor.py    # fastf1.livetiming wrapper (Fase 3)
│   │   └── replay_ingestor.py     # Carga masiva histórica (Fase 2)
│   ├── services/
│   │   └── state_aggregator.py    # Acumula eventos → produce TimingState
│   └── routers/
│       ├── sessions.py            # GET /api/sessions
│       └── websocket.py           # WS /ws/live
├── frontend/
│   └── lib/
│       ├── main.dart              # ProviderScope entry point
│       ├── app.dart               # MaterialApp.router
│       ├── core/
│       │   ├── theme/             # AppColors, AppTextStyles, TireColors
│       │   ├── router/            # GoRouter
│       │   └── websocket/         # timingSocketProvider
│       ├── models/                # Freezed mirrors de modelos Pydantic
│       ├── providers/             # Riverpod providers
│       └── screens/               # Pantallas Flutter
├── scripts/
│   ├── poc_openf1.py              # Verifica conexión OpenF1
│   └── poc_signalr.py             # Verifica conexión SignalR (solo en sesión viva)
└── docs/                          # Esta documentación
```

## Flujo de datos (Fase 1+)

```
OpenF1 REST API
    │
    ▼ polling cada 1s
OpenF1Client.get_intervals() / get_laps() / get_stints()
    │
    ▼ normalización
RawTimingEvent(source="openf1", event_type="interval", ...)
    │
    ▼
StateAggregator.process(event)
    │  acumula en memoria: dict[driver_number → DriverRow]
    ▼
StateAggregator.snapshot() → TimingState
    │
    ▼ cada 1 segundo (token bucket)
WebSocket Hub → broadcast a todos los clientes conectados
    │
    ▼ JSON
Flutter timingSocketProvider → StreamProvider<TimingState>
    │
    ▼ rebuild acotado por driverRowProvider.family(driverNumber)
DriverRow widget (solo reconstruye la fila que cambia)
```

## Flujo de datos — Replay histórico

```
FastF1.get_session(year, event, session_name)
    │ descarga y cachea datos en fastf1_cache/
    ▼
replay_ingestor.load_session() → list[ReplayEvent]
    │ eventos ordenados por offset_ms (lap_completed, pit_in, pit_out)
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

## Decisiones de arquitectura

Ver `docs/decisions/` para el razonamiento detrás de las decisiones principales.
