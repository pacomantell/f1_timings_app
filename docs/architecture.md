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
└─────────────────────────────────────────────────────────────┘
        │                      │
        ▼                      ▼
  api.openf1.org/v1    livetiming.formula1.com/signalr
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

## Decisiones de arquitectura

Ver `docs/decisions/` para el razonamiento detrás de las decisiones principales.
