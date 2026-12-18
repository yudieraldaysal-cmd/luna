## Why

Luna necesita razonamiento flexible mediante LLM, pero debe preservar el modo offline-first del proyecto. El usuario quiere que la app detecte si hay conexión a Internet y, según el resultado, use un modelo local (Qwen3-1.7B en CPU) o un modelo remoto a través de OpenRouter (API key). Mantener la palabra de activación "Luna" es crítico para la experiencia de usuario. Este cambio introduce la lógica de selección de backend, la abstracción del puerto remoto y la compatibilidad con la personalidad script.

## What Changes

- Add a `ConnectionDetector` utility that checks Internet connectivity (try a lightweight HTTP request to a reliable host, with configurable timeout).
- Add a `LanguageModelBackend` enum (`LOCAL`, `REMOTE`) and a `ModelSelector` that returns the appropriate port implementation based on connectivity.
- Extend the `LanguageModel` protocol in `domain/llm.py` with an optional `backend` parameter; local adapter (`llama_cpp_model.py`) keeps working as before; remote adapter (`remote_model.py`) sends POST to OpenRouter endpoint.
- Route GREETING and FALLBACK utterances through the selected model; TIME/DATE/ECHO and action commands remain deterministic.
- Degrade gracefully: if remote fails (no key, network error), fall back to local model; if local fails, fall back to rule-based responses.
- Keep wake word `"Luna"` and BACKGROUND/FOREGROUND modes intact.
- New dependency: `httpx` (or `requests`) for remote calls; `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` in config.
- Explicit non-goals: no changes to wake word, no changes to BACKGROUND/FOREGROUND, no persistent memory in this change.

## Capabilities

### New Capabilities
- `offline-first-llm-orchestration`: Detecta conectividad e enruta las utterances al modelo local o remoto, con degradación Graceful.

### Modified Capabilities
- `local-llm-conversation`: La capacidad existente de respuestas conversacionales locales pasa a ser el backend por defecto cuando no hay conexión. Sin cambios en su spec si el cambio `local-llm-conversation` ya está validado.

## Impact

- **Code**: `src/luna/config.py` (add `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `CONNECTIVITY_TIMEOUT`); `src/luna/domain/llm.py` (añadir parámetro `backend` al protocol); `src/luna/llm/remote_model.py` [nuevo]; `src/luna/llm/llama_cpp_model.py` (mantener, ahora es backend LOCAL); `src/luna/app/voice_loop.py` (usar `ModelSelector` antes de `_respond`); `src/luna/cli/main.py` (leer key de env o config).
- **Dependencies**: `httpx` agregado a `pyproject.toml` / `requirements.txt` (solo para backend remoto, opcional).
- **Assets**: Ninguno nuevo; se reutilizan `models/qwen3-1.7b-q4_k_m.gguf` y la key de OpenRouter que el usuario proporcione.
- **Systems**: Se preserva la operación offline-first; cuando hay red y key válida, las respuestas van al modelo remoto (generalmente más inteligente, mayor latencia de red); cuando no, usan el modelo local (latencia CPU, sin dependencia de red).
- **Testing**: Tests unitarios para `ConnectionDetector` (mock internet); tests de integración para cambiar de backend; manual E2E: "Luna" + contexto online → modelo remoto; "Luna" + sin internet → modelo local.

