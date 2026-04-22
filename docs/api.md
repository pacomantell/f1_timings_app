# Referencia de API

Base URL: `http://localhost:8000` (desarrollo)

## REST

### `GET /health`

Comprueba que el servidor está activo.

**Respuesta `200 OK`:**
```json
{ "status": "ok" }
```

---

### `GET /api/sessions`

Lista sesiones de F1 de un año dado. Proxy directo a OpenF1.

**Query params:**

| Param | Tipo | Default | Descripción |
|-------|------|---------|-------------|
| `year` | int | 2024 | Temporada F1 |

**Respuesta `200 OK`:** array de objetos sesión de OpenF1.

```json
[
  {
    "session_key": 9662,
    "session_name": "Race",
    "country_name": "Abu Dhabi",
    "date_start": "2024-12-08T13:00:00+00:00",
    "year": 2024
  }
]
```

---

## WebSocket

### `WS /ws/live`

Stream de timing en vivo. El servidor emite un mensaje cada segundo cuando hay sesión activa, o un heartbeat cada 10 segundos cuando no hay datos.

**Conectar:** `ws://localhost:8000/ws/live`

**Formato de mensaje (envelope):**

Todos los mensajes del servidor siguen el mismo envelope. El cliente debe leer `msg_type` para discriminar y parsear `payload` acorde.

```json
{
  "msg_type": "timing_state",
  "payload": { ... }
}
```

**Mensaje `timing_state`** (cada ~1 segundo durante sesión activa):

```json
{
  "msg_type": "timing_state",
  "payload": {
    "timestamp": "2024-12-08T13:05:32.123000+00:00",
    "session": {
      "session_key": 9662,
      "session_name": "Race",
      "circuit_short_name": "ABU",
      "lap_number": 42,
      "total_laps": 58,
      "track_status": "green"
    },
    "drivers": [
      {
        "driver_number": 1,
        "position": 1,
        "name_acronym": "VER",
        "team_name": "Red Bull Racing",
        "team_colour": "3671C6",
        "headshot_url": "https://...",
        "gap_to_leader": 0.0,
        "interval": null,
        "last_lap": 94.123,
        "best_lap": 93.876,
        "sector_1": { "value": 28.1, "status": "purple" },
        "sector_2": { "value": 32.4, "status": "green" },
        "sector_3": { "value": 33.6, "status": "yellow" },
        "compound": "SOFT",
        "tyre_laps": 12,
        "drs_active": true,
        "in_pit": false,
        "msg_type": "timing_state"
      }
    ],
    "msg_type": "timing_state"
  }
}
```

**Mensaje `heartbeat`** (cada 10 segundos cuando no hay sesión activa):

```json
{
  "msg_type": "heartbeat",
  "payload": { "ts": "2024-12-08T13:05:32.123000+00:00" }
}
```

**Tipos de `msg_type`:**

| Valor | Cuándo | Implementado |
|-------|--------|:------------:|
| `timing_state` | Update normal de timing (1Hz) | Fase 1 |
| `heartbeat` | Keep-alive cada 10s sin sesión activa | Fase 1 |
| `semaphore` | Evento de luces de salida | Fase 2 |

**Comportamiento del cliente:**
- El cliente Flutter filtra mensajes `heartbeat` silenciosamente; solo emite `TimingState` al stream Riverpod.
- Reconexión diferenciada según el tipo de cierre:
  - Cierre limpio del servidor (`onDone`): reconexión fija de 1s sin incrementar el backoff. Cubre reinicios controlados del servidor.
  - Error de red o protocolo (`onError`): backoff exponencial 1s → 2s → 4s → … → 30s (máximo).
- El cliente no envía mensajes al servidor en Fase 1 (conexión unidireccional).
- La URL WebSocket se resuelve en tiempo de compilación: `--dart-define=WS_URL=wss://...` para producción HTTPS; `ws://localhost:8000/ws/live` como fallback de desarrollo.

**Valores de `track_status`:**

| Valor | Significado |
|-------|-------------|
| `green` | Pista libre |
| `yellow` | Bandera amarilla |
| `sc` | Safety Car |
| `vsc` | Virtual Safety Car |
| `red` | Bandera roja |
| `checkered` | Bandera de cuadros |

**Valores de `sector.status`:**

| Valor | Color | Significado |
|-------|-------|-------------|
| `purple` | `#AA00FF` | Mejor tiempo de la sesión |
| `green` | `#00D2BE` | Mejor tiempo personal del piloto |
| `yellow` | `#FFF200` | Tiempo normal en progreso |
| `white` | `#FFFFFF` | Tiempo completado sin clasificar |
| `none` | gris | Sin dato |

### `WS /ws/replay/{session_key}` _(Fase 2)_

Stream de replay de una sesión histórica. Mismo formato que `/ws/live` pero con dilatación temporal controlable.

**Mensajes cliente → servidor:**
```json
{ "action": "play" }
{ "action": "pause" }
{ "action": "seek", "offset_ms": 120000 }
{ "action": "speed", "multiplier": 4 }
```
