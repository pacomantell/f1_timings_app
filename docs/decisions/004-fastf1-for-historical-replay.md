# 004 — FastF1 para replay de sesiones históricas

**Fecha:** 2025-01-01
**Estado:** Aceptada  
**Reemplaza:** uso de OpenF1 REST para ingestión histórica

## Contexto

El objetivo del proyecto incluye el replay de sesiones anteriores a 2023. OpenF1 REST API solo cubre desde la temporada 2023, lo que descarta años relevantes como el histórico 2019–2022.

## Decisión

Usar **FastF1** (`pip install fastf1`) como fuente exclusiva para la carga de sesiones históricas de replay.

FastF1 accede a los streams de timing oficiales de F1 almacenados en los servidores de F1 y los expone como DataFrames de pandas con cobertura desde 2018. Incluye exactamente los campos necesarios para el replay: `LapTime`, `Sector1Time`, `Sector2Time`, `Sector3Time`, `Position`, `Compound`, `TyreLife`, `PitInTime`, `PitOutTime`, `IsPersonalBest`.

## Consecuencias

- **Cobertura**: replay disponible para 2018–presente. Sesiones anteriores a 2018 no tienen sector times en ninguna fuente gratuita.
- **Primera carga**: FastF1 descarga ~50–150 MB por sesión y los cachea en `fastf1_cache/`. Las cargas posteriores son instantáneas.
- **Sin polling**: a diferencia de OpenF1 REST, FastF1 carga la sesión completa de una vez. El ReplayPlayer reconstruye la línea de tiempo localmente.
- **Dependencia**: FastF1 consume datos del live timing oficial de F1, que es no oficial y podría cambiar. Riesgo bajo para datos históricos (ya descargados y cacheados).
- **OpenF1 REST se mantiene** para live timing en Fase 1: tiene mejor latencia para polling en vivo que FastF1 (que está orientado a post-sesión).
