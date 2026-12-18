# Luna

> Asistente personal local con voz, personalidad configurable y razonamiento offline-first.

Luna es el núcleo de un asistente personal: escucha, entiende, decide y ejecuta acciones
del escritorio pasándolas siempre por una puerta de permisos auditable. Todo el
procesamiento de voz y el modelo de conversación opcional corren en tu equipo; el LLM
nunca ejecuta nada por sí mismo.

**Estado:** prototipo funcional `0.1.0` (fase 1) · 245 tests · Python 3.12+ · React + FastAPI

---

## Qué puede hacer hoy

### Voz local

- **Detección de actividad de voz (VAD)** por energía (`EnergyVAD`).
- **Transcripción local** con `faster-whisper` (modelo `faster-whisper-small`, idioma `es`).
- **Síntesis de voz local** con `kokoro-onnx` + reproducción por `sounddevice`.
- **Palabra de activación «Luna»** con puerta de confianza y transliteración cirílica.
- **Dos formas de hablarle:**
  - **Push-to-talk** (web): graba solo mientras mantienes pulsado **Espacio** o el botón del micrófono; al soltar se finaliza el turno.
  - **Modo voz total** (web): escucha continua; se activa por voz o por texto y cada frase debe empezar por «Luna». Al terminar una respuesta, el navegador vuelve a escuchar solo.
- **CLI por estados**: espera la palabra de activación y, tras activarla, mantiene una
  conversación en primer plano hasta decir «descansa».
- **Control por frases**: cambio de modo, modo charla y salida de primer plano.

### Interfaz web (React + Vite + TypeScript)

- Chat de texto con streaming de voz por WebSocket y transcripción parcial en vivo.
- Botón de micrófono push-to-talk y botón de **Voz total**.
- Visualizador de onda para micrófono y respuesta.
- Estado en vivo: conexión, backend (`Reglas` / `Modelo local` / `Modelo remoto`), modo
  charla y voz total.
- Editor de personalidad que persiste en `assets/personality/luna_base.toml`.
- Silenciar las respuestas habladas y alternar tema claro / oscuro / automático.
- Historial de conversación persistente en `localStorage` (últimos 200 mensajes),
  sincronizado entre pestañas y exportable a JSON o Markdown.
- Adjuntar documentos de texto como contexto de los mensajes de texto.
- Atajos: **Espacio** (mantener) para hablar, **Ctrl/Cmd+K** enfocar el campo de texto,
  **Esc** cerrar configuración.

### Acciones del escritorio

Todas las acciones son comandos fijos (`argv`, sin shell) sobre un catálogo tipado:

| Capacidad | Ejemplos de frase | Comportamiento |
|---|---|---|
| Abrir navegador | «abre el navegador» | Lanza el navegador por defecto |
| Abrir sitio conocido | «abre youtube», «abre whatsapp» | YouTube en pestaña del navegador; WhatsApp como web-app |
| Abrir URL | «abre https://ejemplo.com», «abre ejemplo.com» | Solo `http`/`https`; dominios sin esquema admiten TLD comunes |
| Abrir Neovim | «abre neovim», «abre neovim proyecto luna» | Abre Neovim en la carpeta indicada o en `~` |
| Abrir terminal | «abre la terminal» | Nueva ventana de terminal |
| Abrir carpeta | «abre la carpeta proyectos» | Terminal en esa carpeta (dentro de `~`) |
| Gestor de archivos | «abre el gestor de archivos en proyectos» | Abre la carpeta con `xdg-open` |
| Pausar / reanudar | «pausa», «reanuda» | Controla el reproductor con `playerctl` |
| Siguiente / anterior | «siguiente», «anterior» | Salta de pista |
| Reproducir música | «pon música», «reproduce música» | Reanuda o aleatorio de `~/Music` |
| Reproducir archivo | «reproduce canción X», «pon video X» | Busca en `~/Music` y `~/Videos` |
| Actividad del sistema | «muestra la actividad del sistema» | Lee CPU y memoria de `/proc` (solo lectura) |
| Monitor del sistema | «abre el monitor del sistema» | Lanza `btop` en una terminal |

Las frases destructivas o administrativas («borra», «apaga», «instala», «sudo»,
«formatea», «contraseña», «root»…) se rechazan siempre.

### Conversación local opcional

- Con `models/qwen3-1.7b-q4_k_m.gguf` presente se carga un modelo GGUF local vía
  `llama-cpp-python`.
- En **modo charla**, los saludos y preguntas abiertas se responden con el modelo usando
  identidad, personalidad, historial reciente y prompt de sistema.
- Sin modelo (o si falla), Luna responde con reglas deterministas y lo indica como
  backend `rules`.
- El modelo solo **propone texto**: no tiene acceso a herramientas ni al ejecutor.

### Seguridad y auditoría

Toda acción sigue este camino antes de ejecutarse:

1. **Parser** (`domain/actions.py`) traduce la frase en un `ActionRequest` tipado.
2. **Catálogo** (`domain/capabilities/`) declara el `ToolSpec`: parámetros, tipo, longitud
   máxima y nivel de riesgo (`read`, `launch`).
3. **Validación** comprueba capacidad conocida, parámetros obligatorios/longitud y URLs
   `http`/`https`.
4. **PermissionGate** (`domain/permissions.py`) decide `allow` / `deny` / `confirm`.
   Hoy solo se permiten `read` y `launch`; el resto se deniega.
5. **Executor** (`tools/executor.py`) lanza procesos con `subprocess.Popen(argv)` **sin
   shell**, resuelve carpetas solo bajo `~` y medios solo bajo `~/Music` y `~/Videos`.
6. **AuditLog** (`tools/audit.py`) escribe una línea JSONL por intento (permitido o
   denegado) en `~/.local/state/luna/audit.jsonl` con `ts`, `tool`, `params`, `decision`,
   `source` y `outcome`.

---

## Arquitectura

```mermaid
flowchart LR
    subgraph Clientes
        CLI["CLI de voz<br/>VAD → STT → wake word → TTS"]
        WEB["Web React + Vite"]
    end

    SVC["LunaService<br/>núcleo único de decisión"]
    API["FastAPI<br/>REST + WebSocket"]
    CONTROL["Frases de control"]
    ROUTER["Router determinista"]
    LLM["Modelo local opcional<br/>llama.cpp"]
    PARSE["Parser de acciones"]
    VAL["Catálogo + validación"]
    GATE["PermissionGate"]
    EXEC["Executor argv fijo"]
    AUDIT["AuditLog JSONL"]

    CLI --> SVC
    WEB --> API
    API --> SVC
    SVC --> CONTROL
    SVC --> ROUTER
    SVC --> LLM
    SVC --> PARSE
    PARSE --> VAL
    VAL --> GATE
    GATE --> EXEC
    EXEC --> AUDIT
```

- `LunaService` es la **única ruta de decisión** compartida por CLI y web: modos,
  control, router, modelo, capacidades, permisos y auditoría.
- `VoiceLoop` (CLI) y las rutas FastAPI son adaptadores finos de audio/transporte.
- Los modelos se sustituyen por interfaces del dominio (`STT`, `TTS`, `VAD`,
  `WakeWordEngine`, `LanguageModel`).

### Estructura del proyecto

```
src/luna/
├── cli/main.py              # entrada `luna` y `luna serve`
├── config.py                # rutas, voces, apps web, umbrales y comandos externos
├── service.py               # LunaService: decisión compartida CLI + Web
├── phrase_defaults.py       # fuente de frases por defecto
├── app/voice_loop.py        # máquina de estados de voz (CLI)
├── api/                     # FastAPI (server, models, rutas REST/WS)
│   └── routes/              # status, text, voice, mode, personality, files
├── domain/                  # lógica pura y puertos
│   ├── actions.py           # parser de comandos y frases prohibidas
│   ├── capabilities/        # ToolSpec, catálogo de 15 capacidades y validación
│   ├── control.py           # frases de control (charla / voz total)
│   ├── permissions.py       # PermissionGate
│   ├── router.py            # intenciones deterministas (es/en)
│   ├── prompt.py            # identidad + personalidad + historial
│   ├── matching.py          # Levenshtein, fonética y transliteración
│   └── ...                  # interfaces STT/TTS/VAD/LLM, frases, conversación
├── llm/llama_cpp_model.py   # adaptador local llama.cpp (Qwen3)
├── tools/
│   ├── executor.py          # ejecución de acciones permitidas
│   └── audit.py             # registro JSONL de decisiones
└── voice/                   # EnergyVAD, WhisperSTT, KokoroTTS, WhisperWakeWord
scripts/tts_bench.py         # banco de voces locales (experimento)
web/                         # cliente React + Vite + TypeScript
openspec/                    # propuestas, diseños y especificaciones por cambio
tests/                       # 17 módulos unittest (245 pruebas)
```

---

## Requisitos

- **Python 3.12–3.13**.
- **Node.js 20+** solo para compilar el frontend.
- **Micrófono** y salida de audio (PortAudio vía `sounddevice`).
- **Linux orientado a Omarchy** para las acciones de escritorio. Comandos externos usados
  según la acción: `alacritty`, `omarchy`, `xdg-open`, `playerctl`, `mpv`, `btop`.
- **Modelos y assets** (no están en el repo):
  - `models/faster-whisper-small/` — modelo de transcripción (`Systran/faster-whisper-small`).
  - `assets/kokoro-v1.0.onnx` y `assets/voices-v1.0.bin` — modelo y voces de Kokoro.
  - Opcional: `models/qwen3-1.7b-q4_k_m.gguf` — modelo de conversación local.
- `assets/personality/luna_base.toml` **sí está incluido** en el repo.

---

## Instalación

```bash
git clone https://github.com/yudieraldaysal-cmd/luna.git
cd luna

# Entorno Python (recomendado: uv)
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e .

# Alternativa con pip
python3.12 -m venv .venv
.venv/bin/pip install -e .

# Frontend (necesario para la UI web)
cd web
npm ci
npm run build
cd ..
```

Coloca los modelos y assets en las rutas indicadas en **Requisitos**. Si falta el modelo
de conversación, Luna funciona igualmente con el backend de reglas.

---

## Uso

### 1. Modo voz por terminal

```bash
.venv/bin/luna          # por defecto equivale a: luna voice
```

Flujo:

1. Luna espera en segundo plano hasta oír «Luna».
2. Si solo oye la palabra de activación, responde con una invitación y entra en primer
   plano.
3. En primer plano puedes hablar sin repetir «Luna»; para volver a segundo plano di
   «descansa».
4. Si la confianza de la transcripción es baja, pide repetir en lugar de actuar.

### 2. Modo web

```bash
.venv/bin/luna serve --host 0.0.0.0 --port 8080
```

Opciones disponibles con `--help` (`--host`, `--port`, `--reload`).

Abre <http://localhost:8080>. Documentación interactiva de la API:
<http://localhost:8080/docs>. Si `web/dist` no existe, la raíz devuelve un JSON
informativo en lugar de la interfaz.

### 3. Modos de voz y frases de control

| Modo | Cómo se activa | Comportamiento |
|---|---|---|
| Push-to-talk | Mantener **Espacio** o el botón del micrófono | Graba solo mientras la tecla/botón está pulsado; al soltar se envía el turno |
| Voz total | Decir «Luna, modo voz total» o «modo voz total» (también escrito o botón) | Escucha continua; cada frase debe empezar por «Luna»; tras cada respuesta vuelve a escuchar |

| Para… | Frases aceptadas (voz o texto) |
|---|---|
| Activar voz total | «modo voz total», «activar modo voz total», «modo de voz total», «modo manos libres», «modo escucha continua» |
| Desactivar voz total | «desactivar modo voz total», «desactivar el modo voz total», «modo voz normal», «salir de modo voz total», «parar modo voz total» |
| Activar modo charla | «modo charla», «activar modo charla», «modo conversacion» |
| Desactivar modo charla | «desactivar modo charla», «modo normal», «salir de modo charla» |
| Salir de primer plano (CLI) | «descansa» |

En la **web y por texto**, las frases de control se reconocen también sin la palabra de
activación y en push-to-talk; el estado de los modos vive en el servidor, no solo en la
UI. En el **CLI** cada turno requiere la palabra de activación salvo que ya estés en
primer plano (entras al activar y sales con «descansa»); «Luna, modo voz total» cambia el
estado que expone el servicio, pero la escucha continua del CLI es el modo primer plano.

### 4. Interfaz web

- **Push-to-talk:** mantén pulsada la barra espaciadora (fuera de campos de texto) o el
  botón del micrófono y suelta para enviar.
- **Voz total:** pulsa el botón del dock; cambia a escucha continua y el chip de estado
  muestra «Voz total». También se activa/desactiva por voz o escribiendo la frase.
- **Adjuntos:** el botón de clip sube un documento de texto (`.txt`, `.md`, `.markdown`,
  `.json`, `.csv`, `.log`, `.py`, `.toml`, `.yaml`, `.yml`; máx. 512 KB) y se envía como
  contexto en los mensajes de texto mientras permanezca adjunto (se quita con su botón).
- **Configuración (⚙):** editar personalidad, exportar conversación y cerrar con `Esc`.

---

## API

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/health` | Comprobación básica del servicio |
| `GET` | `/api/status` | Estado: `online`, `backend`, `mode`, `conversational_mode`, `version`, `uptime_seconds`, `voice_mode` |
| `POST` | `/api/text` | Texto → respuesta. Cuerpo: `{ "text": "...", "file_ids": ["..."]? }` |
| `POST` | `/api/voice/turn` | Sube un WAV (`multipart/form-data`, campo `audio`) → transcripción, respuesta y WAV en base64 |
| `WS` | `/api/ws/audio` | Streaming PCM 16 kHz → parciales → respuesta JSON + WAV binario |
| `POST` | `/api/tts` | `{ "text": "..." }` → `audio/wav` |
| `POST` | `/api/voice/start` | Devuelve un `session_id` informativo (stub) |
| `POST` | `/api/voice/stop?session_id=...` | Confirma parada de sesión (stub) |
| `POST` | `/api/mode/toggle` | `{ "enabled": true\|false\|null }`; `null` alterna modo charla |
| `POST` | `/api/mode/voice` | `{ "enabled": true\|false\|null }`; `null` alterna voz total |
| `GET` | `/api/personality` | Lee los rasgos de personalidad |
| `PATCH` | `/api/personality` | Actualiza rasgos y persiste en `assets/personality/luna_base.toml` |
| `POST` | `/api/files` | Sube un documento de texto adjunto (`multipart/form-data`, campo `file`) |
| `GET` | `/api/files` | Lista los documentos adjuntos en memoria |
| `DELETE` | `/api/files/{document_id}` | Elimina un documento adjunto |
| `GET` | `/docs` | Documentación OpenAPI interactiva |

**Respuesta de `/api/text`:** `text`, `intent`, `backend` (`rules` / `local` / `remote`),
`mode`, `conversational_mode`, `voice_mode`.

**Protocolo WebSocket `/api/ws/audio`:**

1. El servidor envía `{"type":"ready","session_id":"..."}`.
2. El cliente envía PCM `Int16LE` mono a 16 kHz como frames binarios.
3. El cliente envía controles JSON: `{"type":"start"}`, `{"type":"partial"}` (transcripción
   parcial) y `{"type":"stop","wake_gate":true|false}`.
4. El servidor responde con `state` (`listening`, `transcribing`, `thinking`, `speaking`,
   `idle`), `partial`, `no_wake` o `final` (con `transcript`, `response`, `intent`,
   `backend`, `voice_mode`, `conversational_mode`), y por último un frame binario WAV.

Ejemplo rápido:

```bash
curl -s http://127.0.0.1:8080/api/status
curl -s -X POST http://127.0.0.1:8080/api/text \
  -H 'Content-Type: application/json' \
  -d '{"text":"modo voz total"}'
```

---

## Configuración

Casi todo vive en `src/luna/config.py`:

| Ajuste | Valor actual | Uso |
|---|---|---|
| `LANG` / `STT_LANG` / `KOKORO_LANG` | `"es"` | Idioma del router, Whisper y Kokoro |
| `WHISPER_MODEL_PATH` | `models/faster-whisper-small` | Modelo STT |
| `LLM_MODEL_PATH` | `models/qwen3-1.7b-q4_k_m.gguf` | Modelo local opcional |
| `KOKORO_MODEL_PATH` / `KOKORO_VOICES_PATH` | `assets/kokoro-v1.0.onnx` / `assets/voices-v1.0.bin` | TTS |
| `KOKORO_VOICE` | `"bf_isabella"` | Voz actual (candidatas españolas en el banco) |
| `WAKE_WORD` | `"luna"` | Palabra de activación |
| `WAKE_CONFIDENCE_THRESHOLD` | `-0.7` | Umbral de confianza para ejecutar |
| `VAD_THRESHOLD` y tiempos | ver `config.py` | Detección de voz del CLI |
| `WEB_APPS` | youtube (`browser`), whatsapp (`webapp`) | Sitios conocidos y cómo abrirlos |
| `ALLOWED_URL_SCHEMES` | `http`, `https` | Esquemas permitidos para URLs |
| `ALLOWED_FOLDER_ROOTS` | `~` | Raíces para búsqueda de carpetas |
| `ALLOWED_MEDIA_ROOTS` | `~/Music`, `~/Videos` | Raíces para reproducción |
| `AUDIT_LOG_PATH` | `~/.local/state/luna/audit.jsonl` | Registro de capacidades |
| `CONNECTIVITY_URL` | `https://cloudflare.com/cdn-cgi/trace` | Sonda de `online` en `/api/status` |
| `LLM_MAX_TOKENS`, `LLM_TEMPERATURE`, `LLM_HISTORY_TURNS`, `LLM_CONTEXT_TOKENS` | ver `config.py` | Parámetros del modelo local |

**Privacidad y red:** la voz, el texto, los adjuntos y el historial no salen del equipo.
El backend solo hace una petición HTTP externa para la sonda de conectividad de
`/api/status` (configurable); el modelo de conversación es local. El backend remoto
(`remote`) está previsto pero no implementado.

### Añadir una capacidad

1. Nuevo miembro en `ActionId` (`domain/actions.py`).
2. `ToolSpec` en `domain/capabilities/catalog.py` (parámetros, riesgo, descripción).
3. Regla de parseo en `domain/actions.py`.
4. Handler en `tools/executor.py` que devuelva un `LaunchResult` con `argv` fijo.
5. Tests en `tests/test_actions.py`, `tests/test_executor.py` y `tests/test_capabilities.py`.

El `PermissionGate` y la auditoría se aplican solos al pasar por `LunaService`.

---

## Tests y verificación

```bash
# Suite completa (245 pruebas, sin servidor ni micrófono)
PYTHONPATH=src .venv/bin/python -m unittest discover tests

# Comprobación de sintaxis
PYTHONPATH=src .venv/bin/python -m compileall -q src tests scripts

# Frontend
cd web
npm ci
npm run build
```

Los tests usan solo `unittest` de la biblioteca estándar y no requieren modelos
descargados. La verificación manual de la UI y la voz se hace con `luna serve` o
`luna`.

---

## Banco de voces

```bash
PYTHONPATH=src .venv/bin/python scripts/tts_bench.py
PYTHONPATH=src .venv/bin/python scripts/tts_bench.py --out /tmp/luna_voices
```

Genera muestras WAV en `/tmp/luna_tts_bench` (sin reproducir audio) con las voces
españolas de Kokoro (`ef_dora`, `em_alex`, `em_santa`) y la actual `bf_isabella`, a
distintas velocidades. Sirve para elegir la voz por defecto antes de cambiar
`config.KOKORO_VOICE`. Las voces indicadas como españolas son las incluidas en
`assets/voices-v1.0.bin`; `bf_isabella` es una voz inglesa usada actualmente con
`lang="es"`.

---

## Limitaciones conocidas

- **Precisión del wake word y STT:** el matcher actual acepta coincidencia exacta,
  fuzzy y fonética en cualquier posición, por lo que palabras como «una», «cuna» o
  «lana» pueden activar a Luna; además Whisper aún no recibe un `initial_prompt` con
  el vocabulario de Luna y puede confundir «voz» con «boss». Es la siguiente mejora
  prioritaria del proyecto.
- **Voz por defecto:** `bf_isabella` es una voz inglesa; el banco de voces propone
  alternativas españolas.
- **Adjuntos:** viven en memoria del proceso y solo se aplican a `/api/text`.
- **Sesiones de voz:** `/api/voice/start` y `/api/voice/stop` son stubs informativos;
  el flujo real es `/api/ws/audio` y `/api/voice/turn`.
- **Modelo de conversación:** si falta el GGUF o falla su carga, se usan reglas
  deterministas (`backend: rules`). No hay proveedor remoto todavía.
- **Entorno:** las acciones de escritorio están orientadas a Linux/Omarchy y dependen
  de los comandos externos instalados.

---

## Qué podemos construir a partir de aquí (roadmap)

- **Más capacidades y autonomía:** ampliar el catálogo de comandos y dar a Luna mayor
  conocimiento del sistema y del escritorio.
- **Precisión de voz:** `initial_prompt` con el vocabulario de Luna, wake word estricta
  por posición/alias, emparejamiento tolerante de frases de control y banco de muestras
  grabadas con el micrófono real.
- **Mejor voz:** elegir e integrar una voz española más natural (y evaluar otros motores
  TTS locales, p. ej. Piper) con el banco de comparación.
- **Contexto de sistema y pantalla:** leer procesos, workspaces y pantalla (OCR) mediante
  un `ContextProvider` desacoplado.
- **Integración completa con Omarchy:** contexto del sistema operativo, atajos y
  notificaciones nativas.
- **Voz autónoma:** que Luna inicie el diálogo ante eventos, recordatorios o sugerencias
  importantes.
- **Rostro y expresión visual:** una capa visual para la presencia de Luna (fase
  posterior).
- **Proveedor remoto opcional:** API externa para tareas complejas manteniendo el núcleo
  local y la puerta de permisos.
- **Capacidades declarativas y modo agente:** que el modelo pueda *proponer* `ToolCall`
  contra el catálogo sin ejecutar nunca, y un harness agentivo que pase siempre por
  `LunaService`, `PermissionGate` y auditoría.
- **Web:** sesiones de voz reales para `/api/voice/start|stop`, aviso hablado al arrancar
  el servidor y más controles de estado.

---

## Documentación y principios

- [LUNA_manifest.md](LUNA_manifest.md) — visión y filosofía.
- [LUNA_design_constitution.md](LUNA_design_constitution.md) — principios de diseño.
- [LUNA_project_context.md](LUNA_project_context.md) — contexto y estado del proyecto.
- [LUNA_architecture.md](LUNA_architecture.md) — arquitectura general.
- [AGENTS.md](AGENTS.md) — instrucciones para agentes que modifiquen el proyecto.
- [openspec/](openspec/) — propuestas, diseños, tareas y especificaciones de cada cambio.

Regla de oro: **el modelo propone, el Kernel decide, el PermissionGate autoriza y el
AuditLog registra**. Nada de lo que diga un LLM se ejecuta directamente.
