#!/usr/bin/env python3
"""
PoC: verifica conexión a F1 SignalR oficial via fastf1.
IMPORTANTE: solo funciona durante una sesión F1 en vivo (FP, Q, Race).
Ejecutar: python scripts/poc_signalr.py
Ctrl+C para detener.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def main():
    try:
        from fastf1 import livetiming
    except ImportError:
        print("✗ fastf1 no instalado. Ejecuta: pip install fastf1")
        sys.exit(1)

    print("→ Conectando a F1 SignalR (livetiming.formula1.com)…")
    print("  Nota: solo funciona durante sesión F1 en vivo")
    print("  Ctrl+C para detener\n")

    msg_count = 0

    client = livetiming.SignalRClient(filename=None)

    original_process = getattr(client, "_process_message", None)

    def patched_process(msg):
        nonlocal msg_count
        msg_count += 1
        print(f"[msg #{msg_count}] {str(msg)[:200]}")
        if original_process:
            original_process(msg)

    if original_process:
        client._process_message = patched_process

    client.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n→ Detenido. Mensajes recibidos: {msg_count}")
    finally:
        client.stop()


if __name__ == "__main__":
    main()
