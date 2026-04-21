# 001 — Flutter sobre React Native

**Fecha:** 2025-01-01
**Estado:** Aceptada

## Contexto

La app necesita funcionar en web (primera entrega), Android (objetivo principal) e iOS (futuro), con widgets en pantalla de inicio en Android e iOS.

## Decisión

Usar Flutter con un único codebase Dart.

## Consecuencias

- El paquete `home_widget` soporta widgets nativos en Android (AppWidgetProvider) e iOS (WidgetKit) desde Dart — no hay alternativa equivalente en React Native sin código nativo separado por plataforma.
- Un único codebase reduce la deuda de mantenimiento a largo plazo.
- Curva de aprendizaje de Dart, pero las abstracciones de Riverpod son similares a React hooks.
- La web en Flutter usa CanvasKit (WebAssembly) — primera carga más pesada que React, pero rendimiento de rendering superior para tablas con actualizaciones a 1Hz.
