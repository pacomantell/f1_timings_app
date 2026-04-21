# F1 Live Timing App

Real-time F1 timing table with session replay and semaphore countdown.
Web app first — Android with home screen widgets as the primary target.

**Stack:** Python FastAPI + Flutter (web / Android / iOS single codebase)

---

## Requisitos previos

- Python 3.11+
- Flutter 3.22+ (`flutter --version`)
- Git

---

## Setup inicial (una sola vez)

```bash
# 1. Clona el repo
git clone https://github.com/pacomantell/f1_timings_app.git
cd f1_timings_app

# 2. Crea el entorno virtual de Python e instala dependencias
python -m venv backend/.venv
backend/.venv/Scripts/activate        # Windows
# source backend/.venv/bin/activate   # macOS / Linux
pip install -r backend/requirements.txt

# 3. Instala dependencias Flutter
cd frontend
flutter pub get
dart run build_runner build --delete-conflicting-outputs
cd ..
```

---

## Verificar Fase 0 — PoC de datos

### PoC OpenF1 (funciona siempre)

```bash
# Activa el venv si no lo está
backend/.venv/Scripts/activate        # Windows
# source backend/.venv/bin/activate   # macOS / Linux

# Ejecuta el script
PYTHONUTF8=1 python scripts/poc_openf1.py
```

Salida esperada:
```
→ GET /sessions?year=2024
✓ 123 sessions found for 2024
  session_key=9462 | Bahrain | Day 1 | 2024-02-21
  ...
✓ OpenF1 PoC passed
```

### PoC FastF1 — datos históricos pre-2023

```bash
PYTHONUTF8=1 python scripts/poc_fastf1.py
# Primera ejecución: descarga ~50-150 MB a fastf1_cache/ (1-2 min)
# Ejecuciones siguientes: instantáneo (caché local)
```

Salida esperada:
```
-> Cargando 2019 Monaco Q via FastF1...
✓ 242 vueltas cargadas
✓ Todos los campos de TimingState presentes
Top 5 vueltas en Monaco 2019 Q:
  # 5 VET  Lap 0:10:19.757  |  S1 ...  S2 ...  S3 ...  [SOFT]
  ...
✓ FastF1 PoC passed -- datos pre-2023 disponibles desde 2018
```

### PoC SignalR oficial (solo durante sesión F1 en vivo)

```bash
PYTHONUTF8=1 python scripts/poc_signalr.py
# Ctrl+C para detener
```

---

## Arrancar el backend

```bash
backend/.venv/Scripts/activate        # Windows
PYTHONUTF8=1 uvicorn backend.main:app --reload
# Servidor en http://localhost:8000
```

Endpoints disponibles en Fase 0:

| Endpoint | Descripción |
|----------|-------------|
| `GET /health` | Estado del servidor |
| `GET /api/sessions?year=2024` | Lista de sesiones |
| `WS  /ws/live` | Stream de timing en vivo (stub — Fase 1) |

Prueba rápida con curl:
```bash
curl http://localhost:8000/health
curl "http://localhost:8000/api/sessions?year=2024"
```

---

## Arrancar el frontend

> Descarga primero las fuentes JetBrains Mono y colócalas en `frontend/assets/fonts/`:
> - `JetBrainsMono-Regular.ttf`
> - `JetBrainsMono-Bold.ttf`
>
> Descarga: https://www.jetbrains.com/lp/mono/ → Download

```bash
cd frontend
flutter run -d chrome          # Web
flutter build apk --release    # Android APK
```

---

## Desarrollo completo (dos terminales)

```bash
# Terminal 1 — backend
backend/.venv/Scripts/activate
PYTHONUTF8=1 uvicorn backend.main:app --reload

# Terminal 2 — frontend
cd frontend && flutter run -d chrome
```

---

## Fases de implementación

| Fase | Estado | Descripción |
|------|--------|-------------|
| 0 | ✅ | Scaffolding + PoC OpenF1 y SignalR |
| 1 | ⬜ | Tabla de timing web en vivo (20 pilotos, colores de sector) |
| 2 | ⬜ | Replay de sesiones + semáforo de salida |
| 3 | ⬜ | SignalR oficial + APK Android |
| 4 | ⬜ | Widget en pantalla de inicio Android |
| 5 | ⬜ | Mapa de pista, head-to-head, iOS |
