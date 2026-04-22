# Modelos de Datos

El contrato central entre backend y frontend. **Cualquier cambio requiere actualización coordinada de ambas versiones.**

## TimingState (mensaje WebSocket principal)

### Python / Pydantic (`backend/models/timing_state.py`)

```python
class SectorTime(BaseModel):
    value: float | None = None
    status: Literal["purple", "green", "yellow", "white", "none"] = "none"

class DriverRow(BaseModel):
    driver_number: int
    position: int
    name_acronym: str               # acrónimo 3 letras, ej: "VER"
    team_name: str
    team_colour: str                # hex sin '#', ej: "3671C6"
    headshot_url: str | None = None
    gap_to_leader: float | None = None   # segundos desde el líder
    interval: float | None = None        # segundos desde el piloto anterior
    last_lap: float | None = None        # tiempo de vuelta en segundos
    best_lap: float | None = None
    sector_1: SectorTime = SectorTime()
    sector_2: SectorTime = SectorTime()
    sector_3: SectorTime = SectorTime()
    compound: Literal["SOFT","MEDIUM","HARD","INTERMEDIATE","WET"] | None = None
    tyre_laps: int | None = None         # vueltas con el compuesto actual
    drs_active: bool = False
    in_pit: bool = False

class SessionInfo(BaseModel):
    session_key: int
    session_name: str               # "Race", "Qualifying", "Practice 1", etc.
    circuit_short_name: str         # "ABU", "MON", "SPA", etc.
    lap_number: int | None = None
    total_laps: int | None = None
    track_status: Literal["green","yellow","sc","vsc","red","checkered"] = "green"

class TimingState(BaseModel):
    timestamp: datetime
    session: SessionInfo
    drivers: list[DriverRow]        # ordenado por posición, 20 entradas en carrera
    msg_type: Literal["timing_state","semaphore","heartbeat"] = "timing_state"
```

### Dart (`frontend/lib/models/timing_state.dart`)

Clases inmutables escritas a mano (sin code generation). Incluyen `fromJson`, `copyWith`, `==` y `hashCode` en todas las clases. La comparación por valor es necesaria para que Riverpod detecte correctamente cuándo el estado ha cambiado y evite rebuilds innecesarios (ver ADR 006).

```dart
class SectorTime {
  final double? value;
  final String status; // "purple" | "green" | "yellow" | "white" | "none"

  const SectorTime({this.value, this.status = 'none'});
  factory SectorTime.fromJson(Map<String, dynamic> json);
  SectorTime copyWith({double? value, String? status});
}

class DriverRow {
  final int driverNumber;
  final int position;
  final String nameAcronym;
  final String teamName;
  final String teamColour;   // hex sin '#', ej: "3671C6"
  final String? headshotUrl;
  final double? gapToLeader;
  final double? interval;
  final double? lastLap;
  final double? bestLap;
  final SectorTime sector1;
  final SectorTime sector2;
  final SectorTime sector3;
  final String? compound;    // "SOFT" | "MEDIUM" | "HARD" | "INTERMEDIATE" | "WET"
  final int? tyreLaps;
  final bool drsActive;
  final bool inPit;

  const DriverRow({required driverNumber, required position, required nameAcronym,
    required teamName, required teamColour, headshotUrl, gapToLeader, interval,
    lastLap, bestLap, sector1 = const SectorTime(), sector2 = const SectorTime(),
    sector3 = const SectorTime(), compound, tyreLaps, drsActive = false, inPit = false});
  factory DriverRow.fromJson(Map<String, dynamic> json);
  DriverRow copyWith({...});
}

class SessionInfo {
  final int sessionKey;
  final String sessionName;
  final String circuitShortName;
  final int? lapNumber;
  final int? totalLaps;
  final String trackStatus; // "green" | "yellow" | "sc" | "vsc" | "red" | "checkered"

  const SessionInfo({required sessionKey, required sessionName,
    required circuitShortName, lapNumber, totalLaps, trackStatus = 'green'});
  factory SessionInfo.fromJson(Map<String, dynamic> json);
}

class TimingState {
  final DateTime timestamp;
  final SessionInfo session;
  final List<DriverRow> drivers;
  final String msgType;

  const TimingState({required timestamp, required session,
    required drivers, msgType = 'timing_state'});

  /// Desenvuelve el envelope WebSocket: {"msg_type": ..., "payload": {...}}
  factory TimingState.fromEnvelope(Map<String, dynamic> envelope);
  factory TimingState.fromJson(Map<String, dynamic> json);
}
```

> **Nota de implementación:** las clases Dart son hand-written (no usan `@freezed` ni build_runner). No es necesario ejecutar `dart run build_runner` para los modelos de timing. Sí puede ser necesario para otros providers si se añaden en el futuro.

### Mapeo de nombres de campo (snake_case ↔ camelCase)

| Pydantic (backend) | Dart (frontend) |
|--------------------|-----------------|
| `driver_number` | `driverNumber` |
| `name_acronym` | `nameAcronym` |
| `team_colour` | `teamColour` |
| `headshot_url` | `headshotUrl` |
| `gap_to_leader` | `gapToLeader` |
| `last_lap` | `lastLap` |
| `best_lap` | `bestLap` |
| `sector_1/2/3` | `sector1/2/3` |
| `tyre_laps` | `tyreLaps` |
| `drs_active` | `drsActive` |
| `in_pit` | `inPit` |
| `session_key` | `sessionKey` |
| `session_name` | `sessionName` |
| `circuit_short_name` | `circuitShortName` |
| `lap_number` | `lapNumber` |
| `total_laps` | `totalLaps` |
| `track_status` | `trackStatus` |
| `msg_type` | `msgType` |

---

## RawTimingEvent (`backend/models/raw_event.py`)

Interfaz interna entre ingestores y StateAggregator. No se expone al cliente.

```python
class RawTimingEvent(BaseModel):
    source: Literal["openf1", "signalr", "replay"]
    event_type: str          # valores en uso (Fase 1):
                             #   "session_init"   — metadata de sesión
                             #   "driver_init"    — datos fijos de piloto
                             #   "position_update"— posición en pista
                             #   "interval_update"— gap al líder e intervalo
                             #   "lap_completed"  — vuelta completada con sectores
                             #   "stint_update"   — compuesto y vida del neumático
    session_key: int
    driver_number: int | None = None
    timestamp: datetime
    payload: dict[str, Any]  # datos normalizados del ingestor
```

---

## Esquema SQLite (`backend/db/tables.sql`)

```sql
sessions (
    session_key   INTEGER PRIMARY KEY,
    session_name  TEXT,
    circuit_name  TEXT,
    country_name  TEXT,
    date_start    TEXT,
    year          INTEGER,
    total_laps    INTEGER,
    ingested_at   TEXT
)

replay_events (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_key     INTEGER REFERENCES sessions,
    event_offset_ms INTEGER,   -- milisegundos desde el inicio de la sesión
    event_type      TEXT,
    driver_number   INTEGER,
    payload         TEXT       -- JSON serializado
)
-- índice: (session_key, event_offset_ms) para seeks eficientes en replay
```
