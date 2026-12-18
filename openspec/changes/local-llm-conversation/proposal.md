## Why

Phase 1 routes every non-action utterance through a deterministic rule router whose coverage ends at greetings, time, date and echo; anything else falls into a fixed "I don't know how to help with that yet" fallback. Luna cannot converse. The project context lists LLM reasoning as the next missing layer, and a validated local model (Qwen3-1.7B Q4_K_M, CPU) is already available in the repository root. This change introduces the first LanguageModel integration while preserving Luna's identity rules: the model is a replaceable resource behind a domain port, never the personality itself (Design Constitution II, X).

## What Changes

- Add a `LanguageModel` port (Protocol) plus `Completion` value object in `domain/`, keeping all LLM knowledge out of the application layer.
- Add a llama.cpp adapter (`luna/llm/`) that runs `models/qwen3-1.7b-q4_k_m.gguf` on CPU with thinking disabled at generation time (Qwen3 `/no_think` soft switch) and a defensive `thinking` strip before any text reaches TTS.
- Route GREETING and FALLBACK utterances through the LLM **only when the conversational mode is active**; TIME/DATE/ECHO and the action path remain deterministic and untouched.
- Conversational mode is **OFF by default** and toggled by voice commands: "Luna, modo charla" (activate) / "Luna, modo normal" (deactivate).
- Degrade gracefully to the existing rule-based response when the model fails to load or errors at runtime (offline-first resilience).
- Introduce a `PhraseSource` port for activation/unsure/exit phrase pools, with a `TimeBucketPhraseSource` implementation so wake-word confirmations gain situational awareness ("buenos días" vs night variants) at zero runtime latency.
- Move `Qwen3-1.7B-Q4_K_M.gguf` from the repository root to `models/` and gitignore `*.gguf`.
- New dependency: `llama-cpp-python`.
- Explicit non-goals: no tools/actions for the LLM, no persistent memory, no contextual personality modulation (next change), no streaming TTS.

## Capabilities

### New Capabilities
- `local-llm-conversation`: LLM-backed conversational responses for greeting/fallback utterances with bounded generation, thinking-mode suppression, session history and graceful degradation to rule-based replies.
- `situational-phrases`: Replaceable phrase pools (`PhraseSource`) for activation prompts, unsure prompts and exit phrases, including time-of-day bucketing.

### Modified Capabilities
- None. Deterministic intents, actions, executor, wake word, VAD, STT and TTS keep their current spec-level behavior; `VoiceLoop` gains an optional model parameter whose absence preserves today's behavior exactly.

## Impact

- **Code**: `domain/llm.py`, `domain/prompt.py`, `domain/conversation.py`, `domain/phrases.py` (new); `app/voice_loop.py` (fallback branch + phrase source); `cli/main.py` (composition); `config.py` (LLM tunables + phrase buckets).
- **Dependencies**: `llama-cpp-python` added to `pyproject.toml` / `requirements.txt` (justified: offline GGUF inference for models already downloaded, adapter swappable later).
- **Assets**: `Qwen3-1.7B-Q4_K_M.gguf` relocated to `models/`; `.gitignore` extended.
- **Systems**: Offline operation preserved; CPU-only inference adds seconds of latency only on the conversational branch.
- **Testing**: Pure-domain tests with fake model/clock; manual E2E checklist for voice flow.
