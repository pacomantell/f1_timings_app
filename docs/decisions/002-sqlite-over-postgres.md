# 002 — SQLite sobre PostgreSQL (inicio)

**Fecha:** 2025-01-01
**Estado:** Aceptada

## Contexto

El backend necesita persistir sesiones históricas para el replay. La pregunta es qué base de datos usar desde el principio.

## Decisión

Empezar con SQLite via `aiosqlite` con WAL mode activado.

## Consecuencias

- Cero infraestructura adicional: no requiere Docker, servidor de base de datos, ni configuración de conexiones.
- WAL mode permite lecturas concurrentes sin bloquear escrituras — suficiente para el caso de uso de replay.
- Migrar a PostgreSQL cuando el volumen de sesiones almacenadas supere ~10.000 o cuando se necesite acceso multi-proceso real.
- El ORM no es necesario en esta fase; las queries SQL directas vía aiosqlite son suficientes y más transparentes.
