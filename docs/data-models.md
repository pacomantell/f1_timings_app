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

### Dart / Freezed (`frontend/lib/models/timing_state.dart`)

```dart
@freezed
class SectorTime with _$SectorTime {
  const factory SectorTime({
    double? value,
    @Default('none') String status,
  }) = _SectorTime;
  factory SectorTime.fromJson(Map<String, dynamic> json) => _$SectorTimeFromJson(json);
}

@freezed
class DriverRow with _$DriverRow {
  const factory DriverRow({
    required int driverNumber,
    required int position,
    required String nameAcronym,
    required String teamName,
    required String teamColour,
    String? headshotUrl,
    double? gapToLeader,
    double? interval,
    double? lastLap,
    double? bestLap,
    @Default(SectorTime()) SectorTime sector1,
    @Default(SectorTime()) SectorTime sector2,
    @Default(SectorTime()) SectorTime sector3,
    String? compound,
    int? tyreLaps,
    @Default(false) bool drsActive,
    @Default(false) bool inPit,
  }) = _DriverRow;
  factory DriverRow.fromJson(Map<String, dynamic> json) => _$DriverRowFromJson(json);
}

@freezed
class SessionInfo with _$SessionInfo {
  const factory SessionInfo({
    required int sessionKey,
    required String sessionName,
    required String circuitShortName,
    int? lapNumber,
    int? totalLaps,
    @Default('green') String trackStatus,
  }) = _SessionInfo;
  factory SessionInfo.fromJson(Map<String, dynamic> json) => _$SessionInfoFromJson(json);
}

@freezed
class TimingState with _$TimingState {
  const factory TimingState({
    required DateTime timestamp,
    required SessionInfo session,
    required List<DriverRow> drivers,
    @Default('timing_state') String msgType,
  }) = _TimingState;
  factory TimingState.fromJson(Map<String, dynamic> json) => _$TimingStateFromJson(json);
}
```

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
    event_type: str          # "interval", "lap", "stint", "position", "race_control"
    session_key: int
    driver_number: int | None = None
    timestamp: datetime
    payload: dict[str, Any]  # datos crudos del endpoint OpenF1 o mensaje SignalR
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
