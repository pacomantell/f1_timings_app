#!/usr/bin/env python3
"""
PoC: verifica que FastF1 puede cargar una sesión histórica pre-2023
y que los datos de timing son suficientes para el replay.
Ejecutar: python scripts/poc_fastf1.py
(Primera ejecución descarga ~50-150 MB a fastf1_cache/, puede tardar 1-2 min)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import fastf1
import pandas as pd

fastf1.Cache.enable_cache("fastf1_cache")

YEAR, EVENT, SESSION = 2019, "Monaco", "Q"


def main():
    print(f"-> Cargando {YEAR} {EVENT} {SESSION} via FastF1...")
    print("   (primera vez: descarga ~50-150 MB, puede tardar 1-2 min)")

    session = fastf1.get_session(YEAR, EVENT, SESSION)
    session.load(telemetry=False, weather=False, messages=False)

    laps = session.laps
    print(f"\n✓ {len(laps)} vueltas cargadas")
    print(f"  Pilotos: {laps['Driver'].nunique()}")

    required = [
        "DriverNumber", "LapNumber", "LapTime",
        "Sector1Time", "Sector2Time", "Sector3Time",
        "Position", "Compound", "TyreLife",
        "IsPersonalBest", "PitInTime", "PitOutTime",
    ]
    missing = [c for c in required if c not in laps.columns]
    if missing:
        print(f"✗ Columnas faltantes: {missing}")
        sys.exit(1)
    print("✓ Todos los campos de TimingState presentes")

    print(f"\nTop 5 vueltas en {EVENT} {YEAR} {SESSION}:")
    best = laps.sort_values("LapTime").dropna(subset=["LapTime"]).head(5)
    for _, lap in best.iterrows():
        print(
            f"  #{int(lap['DriverNumber']):>2} {lap['Driver']}  "
            f"Lap {lap['LapTime']}  |  "
            f"S1 {lap['Sector1Time']}  "
            f"S2 {lap['Sector2Time']}  "
            f"S3 {lap['Sector3Time']}  "
            f"[{lap['Compound']}]"
        )

    print("\n✓ FastF1 PoC passed -- datos pre-2023 disponibles desde 2018")


if __name__ == "__main__":
    main()
