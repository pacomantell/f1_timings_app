# 006 — Correcciones post code-review de Fase 1

**Fecha:** 2026-04-21
**Estado:** Aceptada

## Contexto

Tras completar la implementación inicial de Fase 1 (timing table web), se realizó un code-review que identificó cuatro áreas de mejora no obvia: detección de sesión estancada, igualdad de modelos Dart para Riverpod, limpieza de dependencias no utilizadas, y el protocolo WebSocket en producción HTTPS. Estas decisiones se documentan aquí porque afectan al comportamiento observable del sistema y a la estrategia de despliegue.

## Decisión

### 1. Detección de sesión estancada (`stale_polls`, umbral 60)

**Problema:** El poller arranca con la sesión más reciente del año. Si esa sesión ya terminó (fuera de temporada, entre carreras), OpenF1 sigue respondiendo con datos válidos de la última carrera pero no llegarán nuevas vueltas. El poller quedaría bloqueado transmitiendo datos congelados indefinidamente.

**Solución:** `_poll_once` devuelve `bool` — `True` si al menos una vuelta nueva fue procesada en ese ciclo. El loop principal (`start_openf1_poller`) mantiene un contador `stale_polls` que se incrementa en cada ciclo sin vueltas nuevas y se resetea a cero cuando se procesa alguna. Al alcanzar 60 polls consecutivos sin vueltas nuevas (≈5 minutos con `openf1_poll_interval_s=5.0`), se fuerza la re-detección de sesión: `session_key = None`.

**Por qué 60:** El tiempo real de timeout es `stale_polls × openf1_poll_interval_s` = 60 × 5s = **5 minutos**. Ese margen es suficientemente largo para no disparar falsos positivos durante períodos sin vueltas en una sesión activa (safety car, pit window, larga pit-stop window), y suficientemente corto para no transmitir datos congelados indefinidamente cuando no hay sesión. El umbral es implícito vía el producto `stale_polls × poll_interval`; si se cambia `openf1_poll_interval_s`, el tiempo real varía proporcionalmente.

**Alternativa descartada:** suscribirse al campo `date_end` de la sesión en OpenF1. Ese campo no siempre se rellena hasta horas después del fin de la sesión, por lo que no es fiable para detección en tiempo real.

### 2. Igualdad de modelos Dart (`==` y `hashCode`)

**Problema:** Los modelos Dart (`SectorTime`, `DriverRow`, `SessionInfo`, `TimingState`) eran clases sin `==` ni `hashCode` sobreescritos. Dart compara objetos por identidad de referencia por defecto, por lo que cada mensaje WebSocket producía objetos distintos aunque los datos fueran idénticos. Riverpod, al comparar el estado anterior con el nuevo, siempre detectaba un cambio y disparaba `build` en todos los `driverRowProvider.family` suscritos, anulando el beneficio del provider selectivo por piloto.

**Solución:** Se añadieron implementaciones manuales de `==` y `hashCode` a todos los modelos. La comparación se hace campo a campo; las listas dentro de `TimingState` (campo `drivers`) usan `listEquals` de Flutter para comparación estructural.

**Nota:** esta necesidad habría sido satisfecha automáticamente con `@freezed`, pero ADR 005 decidió no usar Freezed en Fase 1. Los modelos hand-written con `==`/`hashCode` manuales son la alternativa correcta.

### 3. Limpieza de dependencias (`pubspec.yaml`)

**Problema:** `pubspec.yaml` declaraba dependencias que no se usan en Fase 1 pero que formaban parte del plan para fases futuras: `home_widget`, `flutter_background_service`, `cached_network_image`, `freezed_annotation`, `json_annotation`, `riverpod_annotation`, y las dev-deps `freezed`, `json_serializable`, `riverpod_generator`, `custom_lint`, `riverpod_lint`, `build_runner`. Estas dependencias aumentan el tiempo de `flutter pub get`, añaden peso al APK, y pueden causar conflictos de versión con dependencias transitivas.

**Decisión:** Eliminar todas las dependencias no utilizadas en Fase 1. Cada dependencia futura se añadirá en la rama correspondiente (`feat/home-widget`, etc.) cuando se implemente la funcionalidad que la requiere.

**Consecuencia:** el proyecto ya no tiene `build_runner` configurado. Si se decide migrar a `@freezed` en el futuro, se deberá añadir `freezed_annotation`, `freezed`, `json_serializable` y `build_runner` explícitamente.

### 4. `ws://` vs `wss://` en producción

**Problema:** El cliente Flutter tenía la URL WebSocket hardcodeada como `ws://localhost:8000/ws/live`. Los navegadores modernos bloquean conexiones `ws://` (no cifradas) cuando la página se sirve desde `https://` (política de mixed-content). Desplegar el frontend en cualquier dominio HTTPS habría roto la conexión WebSocket silenciosamente.

**Solución:** La URL se resuelve en tiempo de compilación usando `String.fromEnvironment('WS_URL', defaultValue: '')`. Si no se provee `--dart-define=WS_URL=...`, se usa `ws://localhost:8000/ws/live` como fallback para desarrollo local. Para producción, el comando de build debe incluir `--dart-define=WS_URL=wss://tu-dominio.com/ws/live`.

**Estrategia de reconexión diferenciada:** se distingue entre cierre limpio del servidor (`onDone`) y error de red/protocolo (`onError`). Un cierre limpio (ej. reinicio controlado del servidor) usa reconexión rápida fija de 1 segundo sin incrementar el backoff. Un error de red usa backoff exponencial de 1s → 2s → 4s → ... → 30s máximo. Esto evita que un reinicio rápido del servidor provoque un backoff largo innecesario.

### 5. Closures mutuamente recursivos en Dart (`late void Function()`)

**Problema:** `timing_socket.dart` definía tres closures locales (`connect`, `scheduleReconnect`, `scheduleReconnectQuick`) que se referenciaban mutuamente. Dart no hace hoisting de declaraciones de funciones locales, por lo que una closure definida antes de otra no puede capturar la variable de la segunda si ambas son `void Function()` simples.

**Solución:** Declarar las variables como `late void Function()` antes de asignar los cuerpos. El modificador `late` permite que la variable exista en el scope desde el momento de la declaración, de forma que las closures capturan la referencia (que se resuelve en tiempo de ejecución), no el valor en el momento de la captura.

**Alternativa descartada:** dividir la lógica en métodos de una clase o usar una variable de clase — innecesariamente verboso para un provider funcional.

## Consecuencias

- **Poller:** el comportamiento ante sesiones terminadas o fuera de temporada es ahora determinista: el sistema oscila entre "detectando sesión" y "transmitiendo" con un ciclo máximo de ~5 min de timeout por staleness + 30s de retry sin sesión.
- **Frontend Riverpod:** los rebuilds selectivos por piloto funcionan correctamente ahora que Dart puede comparar modelos por valor. En sesiones con 20 pilotos, un cambio en un solo piloto reconstruye solo ese `DriverRowWidget`, no los 20.
- **Dependencias:** el grafo de dependencias del proyecto es mínimo para Fase 1. Cualquier adición futura debe ser deliberada y documentada.
- **Despliegue:** para servir el frontend en HTTPS, el `flutter build web --release` debe incluir `--dart-define=WS_URL=wss://...`. El backend también debe estar detrás de un proxy que termine TLS (nginx, Caddy, etc.) para exponer el WebSocket en `wss://`.
