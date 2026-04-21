#!/usr/bin/env python3
"""
PoC: verifica que podemos conectar a OpenF1 y obtener sesiones 2024.
Ejecutar desde la raíz del proyecto: python scripts/poc_openf1.py
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import httpx


async def main():
    base = "https://api.openf1.org/v1"
    async with httpx.AsyncClient(timeout=15.0) as client:
        print("→ GET /sessions?year=2024")
        resp = await client.get(f"{base}/sessions", params={"year": 2024})
        resp.raise_for_status()
        sessions = resp.json()
        print(f"✓ {len(sessions)} sessions found for 2024")
        for s in sessions[:3]:
            print(f"  session_key={s.get('session_key')} | {s.get('country_name')} | {s.get('session_name')} | {s.get('date_start', '')[:10]}")

        if sessions:
            sk = sessions[-1]["session_key"]
            print(f"\n→ GET /drivers?session_key={sk}")
            resp2 = await client.get(f"{base}/drivers", params={"session_key": sk})
            resp2.raise_for_status()
            drivers = resp2.json()
            print(f"✓ {len(drivers)} drivers in session {sk}")
            for d in sorted(drivers, key=lambda x: x.get("driver_number", 99))[:5]:
                print(f"  #{d.get('driver_number'):>2} {d.get('name_acronym')} — {d.get('team_name')}")

    print("\n✓ OpenF1 PoC passed")


if __name__ == "__main__":
    asyncio.run(main())
