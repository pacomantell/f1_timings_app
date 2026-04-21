# 003 — OpenF1 REST en Fase 1, SignalR oficial en Fase 3

**Fecha:** 2025-01-01
**Estado:** Aceptada

## Contexto

Existen dos fuentes de datos para timing F1 en tiempo real:
- **OpenF1 REST API** (`api.openf1.org/v1`): documentada, estable, ~3 segundos de delay, gratuita.
- **F1 Official SignalR** (`livetiming.formula1.com/signalr`): no oficial, ~0.2s de delay, puede cambiar sin aviso, requiere `fastf1.livetiming`.

## Decisión

Usar OpenF1 REST en Fase 1 (web MVP). Integrar SignalR en Fase 3 (Android).

## Consecuencias

- La Fase 1 (web) puede desarrollarse y probarse sin depender de sesiones F1 en vivo: OpenF1 tiene datos históricos completos.
- El StateAggregator recibe `RawTimingEvent` independientemente de la fuente — cambiar de OpenF1 a SignalR no requiere cambios en el hub WebSocket ni en el cliente Flutter.
- El delay de 3s de OpenF1 es aceptable para web; para la app Android en carrera se justifica la complejidad adicional de SignalR.
- Si F1 bloquea el acceso a SignalR, la app sigue funcionando con OpenF1 como fallback.
