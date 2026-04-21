# 005 — Simplificación del modelo de datos en Fase 1

**Fecha:** 2026-04-21
**Estado:** Aceptada

## Contexto

El spec inicial en `CLAUDE.md` describía los modelos de datos como objetivo de diseño, no como implementación verificada. Al implementar Fase 1 con OpenF1 como fuente de datos, surgieron varias tensiones entre el spec original y lo que la API realmente proporciona:

1. **Gaps como strings vs. floats.** OpenF1 devuelve `gap_to_leader` e `interval` como strings con formato variable: `"+1.234"`, `"1 LAP"`, `"2 LAPS"`, o directamente como float. El spec original los definía como `str | None`, lo que habría trasladado la complejidad de parseo al frontend Flutter.

2. **Clases Dart con `@freezed` vs. hand-written.** El spec asumía que los modelos Dart usarían el generador de código Freezed (`@freezed` + `build_runner`). En Fase 1, las clases se escribieron a mano para reducir la superficie de dependencias y evitar el paso de generación de código en el flujo de desarrollo.

3. **Envelope WebSocket.** El spec original mostraba los campos de `TimingState` en el nivel raíz del JSON WebSocket. La implementación real envuelve el payload: `{"msg_type": "...", "payload": {...}}`. Esto permite discriminar el tipo de mensaje antes de deserializar el payload completo.

4. **Heartbeat interval.** El spec mencionaba heartbeat cada 30 segundos. La implementación usa 10 segundos para detectar conexiones muertas más rápidamente.

## Decisión

### Gaps y tiempos como `float | None`

`gap_to_leader` e `interval` se almacenan y transmiten como `float | None` en lugar de `str | None`. El backend (`StateAggregator._parse_time_str`) convierte los strings de OpenF1 en floats antes de almacenarlos en `DriverRow`. Las distancias de más de una vuelta ("1 LAP", "2 LAPS") se convierten a `None` — el frontend los trata como no disponibles.

### Clases Dart hand-written

Los modelos Dart (`SectorTime`, `DriverRow`, `SessionInfo`, `TimingState`) son clases inmutables escritas a mano con `fromJson`, `copyWith` y `toString`. No usan `@freezed` ni requieren `build_runner`. Esta decisión se puede revertir en Fase 3+ si la complejidad de los modelos justifica la generación de código.

### Envelope `{"msg_type", "payload"}`

Todos los mensajes WebSocket siguen el formato `{"msg_type": "...", "payload": {...}}`. El cliente Flutter usa `TimingState.fromEnvelope(map)` que extrae `map['payload']` antes de deserializar. Esto permite añadir nuevos tipos de mensaje (ej. `semaphore` en Fase 2) sin romper el parsing existente.

### Heartbeat cada 10 segundos

El intervalo de heartbeat se reduce de 30s a 10s. La conexión WebSocket tiene un timeout de receive de 30s en el servidor; con heartbeats cada 10s, el cliente puede detectar y reconectar antes de que la conexión sea declarada muerta por el SO.

## Consecuencias

- **Backend:** `StateAggregator` es responsable de normalizar todos los valores de OpenF1 a tipos Python nativos antes de almacenarlos. Los ingestores futuros (SignalR, FastF1) deben hacer lo mismo.
- **Frontend:** el campo `compound` en `DriverRow` es `String?` (no un enum Dart), ya que el conjunto de valores válidos está controlado por el backend Pydantic. Esto elimina la necesidad de mantener el enum sincronizado en dos lenguajes.
- **API contract:** cualquier campo nuevo en `TimingState` o `DriverRow` requiere actualización coordinada en `timing_state.py` y `timing_state.dart`. El envelope WebSocket es estable y no necesita cambiar para añadir nuevos campos dentro de `payload`.
- **Migración a Freezed:** si en el futuro se añaden modelos Dart más complejos (ej. para el replay o el widget Android), se puede migrar a `@freezed` clase por clase sin afectar al resto del sistema.
