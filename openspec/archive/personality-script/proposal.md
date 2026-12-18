
## Why

Luna needs a consistent, scriptable personality that survives across sessions and is independent of the LLM backend. A personality script stored as TOML defines the core traits (humor, sarcasm, curiosity, amability, seriousness) and how they manifest in speech. The `PromptBuilder` injects these traits into the system prompt so the LLM (local or remote) knows "who is Luna". This change does not change the reasoning pipeline; it only shapes the personality expression.

## What Changes

- Add `assets/personality/luna_base.toml` with personality traits and optional sample lines.
- Extend `src/luna/domain/prompt.py` `PromptBuilder` to read the personality TOML and append a system-prompt block shaping tone, humor level, sarcasm restrictions, kindness, and seriousness.
- Personality is loaded once at VoiceLoop init and passed unchanged to every LLM call.
- No changes to wake word, VAD, STT, TTS, router, actions, or executor.
- Explicit non-goals: no changes to the LLM backend selection, no changes to the connectivity logic, no persistent memory (personality is static/configured, not learned).

## Capabilities

### New Capabilities
- `personality-script`: Arquitectura de personalidad scriptada mediante archivo TOML inyectable en system prompt.

### Modified Capabilities
- None. All existing capabilities (local-llm-conversation, offline-first-llm-orchestration) remain unchanged; personality is an additive layer.

## Impact

- **Code**: `assets/personality/luna_base.toml` [nuevo]; `src/luna/domain/prompt.py` (leer TOML + inyectar block de personalidad); Ningún otro archivo cambia su estructura.
- **Dependencies**: Ninguna nueva dependencia (TOML es estándar de Python).
- **Assets**: `assets/personality/luna_base.toml` [nuevo].
- **Systems**: La personalidad se manifiesta en cada respuesta del LLM, pero el backend (local/remoto) y la lógica de flujo se mantienen intactos.

