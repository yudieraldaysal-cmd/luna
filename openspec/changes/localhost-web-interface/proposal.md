## Why

Luna actualmente solo tiene interfaz CLI (voz en consola). El usuario quiere una interfaz web servida en localhost para interactuar con Luna vía texto y audio desde el navegador, manteniendo la arquitectura offline-first y el motor de voz existente. Esto permite usar Luna desde cualquier dispositivo en la red local y abre la puerta a futuras interfaces móviles.

## What Changes

- Extraer `LunaService` del `VoiceLoop` para exponer `handle_text()`, `handle_audio()`, `get_status()`, `toggle_conversational()`
- Añadir servidor HTTP (FastAPI + uvicorn) con endpoints REST y WebSocket
- Servir frontend estático (React/Vite) en `/`
- Nuevo modo CLI: `luna serve --host 0.0.0.0 --port 8080`
- Mantener modo CLI voice (`luna`) como default

## Capabilities

### New Capabilities
- `localhost-web-interface`: Interfaz web servida en localhost con API REST + WebSocket para texto y audio bidireccional.

### Modified Capabilities
- `local-llm-conversation`: Ahora accesible vía HTTP además de CLI
- `personality-script`: Personalidad inyectada en respuestas web
- `offline-first-llm-orchestration`: Backend selection expuesto en `/api/status`

## Impact

- **Code**: `src/luna/service.py`, `src/luna/api/server.py`, `src/luna/cli/main.py`, `web/` (frontend)
- **Dependencies**: `fastapi`, `uvicorn`, `websockets`, `python-multipart`
- **Assets**: Frontend build servido estáticamente
- **Systems**: Arquitectura cliente-servidor local; offline-first preservado
