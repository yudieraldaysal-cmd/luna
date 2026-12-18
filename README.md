# Luna

Asistente personal con voz, personalidad configurable y razonamiento local. Offline-first.

## Requisitos

- Python 3.12–3.13 (el venv del proyecto)
- Node.js 20+ (solo para compilar el frontend)
- Micrófono (para el modo voz)
- `models/faster-whisper-base/` y los assets de Kokoro en `assets/`
- Opcional: `models/qwen3-1.7b-q4_k_m.gguf` para conversación con modelo local

## Instalación

```bash
uv pip install --python .venv/bin/python -e .
uv pip install --python .venv/bin/python fastapi "uvicorn[standard]" websockets pydantic python-multipart httpx
```

## Uso

### Modo voz (por defecto)

```bash
.venv/bin/luna
```

Flujo: di «Luna» → escucha la confirmación → habla tu petición.
Modos de conversación: «Luna, modo charla» / «Luna, modo normal».
Salir del primer plano: «descansa».

### Modo web (localhost)

```bash
.venv/bin/luna serve --host 0.0.0.0 --port 8080
```

Abre <http://localhost:8080>. La UI permite:

- chat de texto
- **push-to-talk**: mantén pulsada la barra espaciadora (o el botón del micrófono) y suelta para enviar
- **modo voz total**: escucha continua con palabra de activación, sin tocar nada
- visualizador de onda (micrófono y respuesta)
- alternar modo charla/normal
- editar la personalidad (se guarda en `assets/personality/luna_base.toml`)
- silenciar la voz de las respuestas
- temas claro / oscuro / automático
- historial de conversación persistente (`localStorage`) con botón de limpiar

Modos de voz:

| Modo | Cómo se activa | Comportamiento |
|---|---|---|
| Push-to-talk | mantener **Espacio** (o el botón) | graba solo mientras la tecla está pulsada |
| Voz total | decir «Luna, modo voz total» o «modo voz total» (también escrito) | escucha continua; cada frase debe empezar por «Luna» |

Para salir de voz total: «desactivar modo voz total», «modo voz normal» o
«salir de modo voz total». Las frases de control se aceptan también por texto y
sin la palabra de activación.

Atajos: mantener **Espacio** para hablar, **Ctrl/Cmd+K** enfocar el campo de texto, **Esc** cerrar el diálogo.

v1.2 añade:

- **Siempre escuchando**: VAD en el navegador que captura la frase y solo la procesa si empieza por «Luna»
- **Adjuntar texto** (`.txt .md .json .csv .py .toml .yaml`): se usa como contexto al conversar
- **Exportar** la conversación a JSON o Markdown desde ⚙
- **Sincronización de pestañas** del historial

Documentación interactiva de la API: <http://localhost:8080/docs>

### Desarrollo del frontend

```bash
cd web
npm install
npm run dev      # http://localhost:5173 con proxy a :8080
npm run build    # genera web/dist, servido por FastAPI
```

## API

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/status` | estado (online, backend, modo) |
| `POST` | `/api/text` | texto → respuesta |
| `POST` | `/api/voice/turn` | WAV → transcripción → respuesta → WAV (base64) |
| `WS` | `/api/ws/audio` | streaming PCM → parciales → respuesta + WAV |
| `POST` | `/api/tts` | texto → WAV |
| `POST` | `/api/mode/toggle` | alternar modo charla |
| `POST` | `/api/mode/voice` | activar/desactivar modo voz total |
| `GET/PATCH` | `/api/personality` | leer/editar rasgos |

## Capacidades y auditoría

Toda acción pasa por un registro tipado antes de ejecutarse:

1. `domain/actions.py` traduce la frase en un `ActionRequest`.
2. `domain/capabilities/` valida la llamada contra el `ToolSpec` (parámetros,
   URLs http/https, longitud).
3. `domain/permissions.py` decide `allow/deny/confirm` (hoy solo `read` y
   `launch` están habilitados).
4. `tools/executor.py` ejecuta con argv fijo, sin shell.
5. `tools/audit.py` deja una línea JSONL por intento en
   `~/.local/state/luna/audit.jsonl`.

Añadir un comando = nuevo miembro en `ActionId` + `ToolSpec` en
`capabilities/catalog.py` + regla en `actions.py` + handler en el executor.

Webs conocidas: `config.WEB_APPS` decide si se abren en pestaña normal
(`mode: "browser"`) o como web-app (`mode: "webapp"`). YouTube usa navegador;
WhatsApp usa web-app.

## Estructura

```
src/luna/
├── app/voice_loop.py     # máquina de estados de voz (CLI)
├── service.py            # LunaService: única ruta de decisión CLI + Web
├── api/                  # FastAPI (routes, models, server)
├── domain/               # puertos y lógica pura (router, acciones, prompt, frases)
│   ├── capabilities/     # catálogo y validación de capacidades
│   ├── control.py        # frases de control (modo charla / voz total)
│   └── permissions.py    # puerta de permisos del Kernel
├── llm/                  # adaptador llama.cpp
├── tools/
│   ├── executor.py       # ejecutor de acciones permitidas
│   └── audit.py          # registro JSONL de decisiones
└── voice/                # VAD, STT, wake word, TTS (adaptadores)
scripts/tts_bench.py      # comparador de voces locales (experimento)
web/                      # cliente React + Vite + TypeScript
```

## Banco de voces

```bash
PYTHONPATH=src .venv/bin/python scripts/tts_bench.py
```

Genera muestras en `/tmp/luna_tts_bench` con las voces españolas de Kokoro
(`ef_dora`, `em_alex`, `em_santa`) y la actual (`bf_isabella`) para elegir con
oído antes de cambiar el adaptador.

## Tests

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover tests
```

## Principios

Ver `LUNA_manifest.md`, `LUNA_design_constitution.md` y `LUNA_project_context.md`.
