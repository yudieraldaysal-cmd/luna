## Context

`VoiceLoop` already orchestrates VAD → STT → wake word → deterministic router/actions → TTS with constructor-injected ports (`app/voice_loop.py`). The rule router answers GREETING/TIME/DATE/ECHO and everything else lands in a fixed fallback string. A Qwen3-1.7B Q4_K_M GGUF sits untracked in the repo root; no inference dependency exists yet. Constitution II/X require identity to be model-independent: personality must not live inside the model.

## Goals / Non-Goals

**Goals**
- Conversational replies on the GREETING/FALLBACK branch only; zero regression elsewhere.
- Identity compiled by Luna-owned code (`PromptBuilder`), model as replaceable resource.
- CPU latency contained: no thinking tokens, short bounded replies.
- Graceful degradation keeps the loop alive without the model.

**Non-Goals**
- No tools/actions from the LLM; its output goes to TTS only.
- No persistent memory or cross-session context.
- No contextual personality modulation (next change); identity block stays constant here.
- No streaming synthesis.

## Decisions

### D1: Port in `domain/`, adapter in `llm/`
`LanguageModel` Protocol + frozen `Completion` value object live in `luna/domain/llm.py`; `luna/llm/llama_cpp_model.py` implements it. The app layer sees only the port — same pattern as STT/TTS/VAD. Alternative rejected: calling llama-cpp directly from `VoiceLoop` would couple orchestration to a vendor.

### D2: llama-cpp-python as first backend
Executes the already-downloaded GGUF offline on CPU; swappable later behind D1's port. Added to both `pyproject.toml` and `requirements.txt`.

### D3: Thinking disabled at generation, stripped defensively
Qwen3 emits `<think>` blocks by default. The installed llama-cpp-python wheel does not accept `chat_template_kwargs`, so suppression relies on two layers owned by the adapter: Qwen3's official `/no_think` soft switch appended to system messages, and a defensive strip of any residual `<think>…</think>` (including unterminated tails) before building `Completion`. `Llama(jinja=True)` loads the GGUF's embedded chat template so prompts are formatted natively. Rationale: keeps the domain pure, guarantees clean speech even if a future backend changes behavior, and avoids burning CPU tokens on reasoning.

### D4: Routing hook inside `_respond`
After `parse_command` returns None, `Router.respond()` still classifies intent. If intent ∈ {GREETING, FALLBACK} and a model is wired, build prompt → generate → speak; otherwise speak the rule response. TIME/DATE/ECHO never reach the model (manifest: cheapest mechanism first).

### D5: Degradation by construction
`VoiceLoop(model=None)` reproduces current behavior exactly; `LlamaCppModel.load()` failure yields `None` in composition instead of crashing startup; generation exceptions fall back to the rule response for that turn. Offline-first resilience without special-case flags.

### D6: Session history as pure domain object
`ConversationHistory` keeps the last N user/assistant exchanges in RAM (config `LLM_HISTORY_TURNS`, default 6), fed after each conversational reply. Pure dataclass → fully testable without inference; resets naturally on process restart.

### D7: PhraseSource replaces direct variant reads
New `PhraseSource` Protocol exposes `prompt_variants()`, `unsure_variants()`, `exit_phrases()`. `TimeBucketPhraseSource` picks activation pools by hour bucket (morning/afternoon/evening/night) via injectable clock and falls back to default pool when a bucket is empty. Zero inference at selection time. LLM-generated phrase caches belong to the next change and will plug into this same port.

### D8: Model relocation
Move only `Qwen3-1.7B-Q4_K_M.gguf` → `models/`; add `*.gguf` to `.gitignore`. The 0.6B file stays where it is until a decision exists for it.

### D9: Conversational mode toggle (opt-in)
LLM-backed replies are **disabled by default**. A new `ConversationalMode` flag in `VoiceLoop` (default `False`) gates the GREETING/FALLBACK→LLM branch. Two new wake-word-free commands toggle it:
- "Luna, modo charla" → enables LLM replies, speaks confirmation from a new phrase pool.
- "Luna, modo normal" → disables LLM replies, speaks confirmation.
The toggle is checked **before** routing in `_respond`; when OFF, GREETING/FALLBACK fall through to the rule-based response. This keeps the deterministic path as the default experience and adds zero latency when the mode is off.

## Risks / Trade-offs

- CPU latency of 1–3 s per conversational turn is accepted for this phase (user-validated on this hardware); mitigated by `LLM_MAX_TOKENS` (~120) and brevity instructions.
- Small-model output quality varies; system prompt fixes language, length and honesty rules (Constitution XI). Output is speech-only, so worst case is an odd sentence, never an action.
- llama-cpp-python wheels can be slow to build; if installation fails on this machine, the change still ships degraded (rule-based behavior) thanks to D5.
