## Context

`VoiceLoop` already orchestrates VAD -> STT -> wake word -> deterministic router/actions -> TTS with constructor-injected ports. The rule router answers GREETING/TIME/DATE/ECHO and everything else lands in a fixed fallback string. A connectivity check utility is now added at the top of `_respond` before any model decision. Constitution II/X require identity to be model-independent: personality must not live inside the model, and the backend switch must be transparent to the orchestration.

## Goals / Non-Goals

**Goals**
- Connectivity detection before each session start; mode (online/offline) persists for the session.
- Backend-agnostic orchestration: `VoiceLoop` sees only a `LanguageModel` port, irrespective of LOCAL/REMOTE.
- Graceful degradation: online -> remote; offline/key-missing -> local; both fail -> rules.
- Wake word and BACKGROUND/FOREGROUND modes completely unchanged.
- Personality script (next change) can inject traits into the system prompt regardless of backend.

**Non-Goals**
- No changes to wake word detection, activation flow, or mode transitions.
- No persistent memory or cross-session context in this change.
- No web interface or API deployment (that is a later change).
- Hard real-time guarantees on network latency.

## Decisions

### D1: ConnectionDetector utility
A new `ConnectionDetector` class checks Internet connectivity at session start (and optionally periodically thereafter). It uses `httpx` with a short timeout (default 3 s) to probe a reliable host (default `http://cloudflare.com/cdn-cgi/trace`). The result is stored in the `VoiceLoop` instance as `self._online` and used to select the backend.

### D2: LanguageModelBackend enum
```python
class LanguageModelBackend(enum.Enum):
    LOCAL = "local"
    REMOTE = "remote"
```
The enum is passed through the `VoiceLoop` constructor and used to select the backend.

### D3: ModelSelector in VoiceLoop
Before the existing routing logic in `_respond`, `VoiceLoop` uses `ModelSelector.select_backend(self._online, self._remote_config)` to decide which adapter to use. The selector returns either the local `LlamaCppModel` instance or a `RemoteModel` instance, both conforming to the `LanguageModel` port.

### D4: Remote model adapter (`remote_model.py`)
- Sends POST to `https://openrouter.ai/api/v1/chat/completions`
- Headers: `Authorization: Bearer ${OPENROUTER_API_KEY}`, `Content-Type: application/json`
- Body: `model: ${OPENROUTER_MODEL}`, `messages: [system_prompt, ...history, user_turn]`
- `chat_template_kwargs` handled via the `/no_think` soft switch (as established in the local change).
- Errors (401, 500, timeout) are caught and treated as "remote unavailable -> switch to local".
- The adapter never logs the API key; it is read from environment variable at import time.

### D5: Config additions
- `CONNECTIVITY_TIMEOUT = 3` (seconds)
- `CONNECTIVITY_PROBE_HOST = "http://cloudflare.com/cdn-cgi/trace"` (or custom)
- `OPENROUTER_API_KEY` (env var, required for remote backend)
- `OPENROUTER_MODEL = "anthropic/claude-3.5-sonnet"` (or whatever the user chooses)
- `LOCAL_MODEL_PATH = Path("models/qwen3-1.7b-q4_k_m.gguf")`

### D5: Degradation by construction (unchanged from local-llm-conversation)
`VoiceLoop(model=None)` reproduces current behavior exactly; model failures yield graceful fallback.

### D6: No wake word changes
The wake word `"Luna"` and the BACKGROUND/FOREGROUND mode logic remain exactly as they are after the previous change `local-llm-conversation`. Zero modifications to `voice_loop.py` wake word handling.

## Risks / Trade-offs

- Network probe adds ~3 s latency at session start (acceptable, happens once).
- Remote backend depends on third-party API availability and rate limits; fallback to local mitigates this.
- Small remote models may vary in quality; system prompt fixes language and honesty rules (Constitution XI).
- If the user has no OpenRouter key, the system degrades to local model or rules gracefully.
