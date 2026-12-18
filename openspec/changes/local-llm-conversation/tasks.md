## 1. Domain Layer (pure, no inference)

- [x] 1.1 Create `src/luna/domain/llm.py` with `LanguageModel` Protocol and frozen `Completion` dataclass (text, finish_reason)
- [x] 1.2 Create `src/luna/domain/conversation.py` with `ConversationHistory` bounded buffer (add user/assistant turns, render to message list, cap at N exchanges)
- [x] 1.3 Create `src/luna/domain/prompt.py` with `PromptBuilder` compiling identity constants + history + user utterance into chat messages
- [x] 1.4 Create `src/luna/domain/phrases.py` with `PhraseSource` Protocol, `StaticPhraseSource` and `TimeBucketPhraseSource` (injectable clock, bucket fallback to default pool)
- [x] 1.5 Add `tests/test_llm_domain.py`: history capping/rendering, prompt building with/without history, fake LanguageModel
- [x] 1.6 Add `tests/test_phrases.py`: bucket selection per hour, empty-bucket fallback, static source parity

## 2. Infrastructure

- [x] 2.1 Add `llama-cpp-python` dependency to `pyproject.toml` and `requirements.txt`
- [x] 2.1b Install 0.3.35 from the prebuilt manylinux wheel (PyPI fetch unstable on this network; sdist download kept truncating)
- [x] 2.2 Move `Qwen3-1.7B-Q4_K_M.gguf` from repo root to `models/qwen3-1.7b-q4_k_m.gguf`; append `*.gguf` to `.gitignore`
- [x] 2.3 Extend `src/luna/config.py`: `LLM_MODEL_PATH`, `LLM_MAX_TOKENS`, `LLM_TEMPERATURE`, `LLM_HISTORY_TURNS`, `LLM_CONTEXT_TOKENS`, phrase time-bucket hour ranges and pools
- [x] 2.4 Create `src/luna/llm/llama_cpp_model.py`: load GGUF on CPU, generate with `enable_thinking: False`, strip residual `<think>` blocks, return `Completion`; expose safe `load()` returning None on failure
- [x] 2.5 Verify the adapter loads the model and completes a short Spanish prompt (manual smoke)

## 3. Application Wiring

- [x] 3.1 Extend `VoiceLoop.__init__` with optional `model: LanguageModel | None = None`, `history: ConversationHistory | None`, and required `phrases: PhraseSource` replacing direct router-variant reads for activation/unsure prompts
- [x] 3.2 Implement conversational branch in `VoiceLoop._respond`: intent in {GREETING, FALLBACK} + model present → PromptBuilder → model → speak; feed both turns into history; any exception → rule response fallback
- [x] 3.3 Use `TimeBucketPhraseSource` for wake-word confirmations and keep exit phrases sourced through the same port
- [x] 3.4 Update `cli/main.py` composition: build `LlamaCppModel` via safe loader (None on failure), wire history and phrase source
- [x] 3.5 Add `self._conversational_mode: bool = False` to `VoiceLoop`; add phrase pool for toggle confirmations in config; implement `_maybe_toggle_conversational(text)` detecting "modo charla"/"modo normal" before routing; gate GREETING/FALLBACK→LLM on `self._conversational_mode`
- [x] 3.6 Add toggle phrase pools to `config.py` (`CONVERSATIONAL_ENABLE_PROMPTS`, `CONVERSATIONAL_DISABLE_PROMPTS`) and wire into `PhraseSource` (static pool, no time buckets)
- [x] 3.7 Extend `cli/main.py` to ensure toggle phrases are available in the composed `PhraseSource`

## 4. Verification

- [x] 4.1 Run full pytest suite; all existing tests pass unchanged with `model=None`
- [ ] 4.2 Manual E2E: "Luna, qué hora es?" → instant rule reply, no inference latency
- [ ] 4.3 Manual E2E: "Luna, hola" → natural Spanish greeting from the model; follow-up question keeps context
- [ ] 4.4 Manual E2E: open question ("cuéntame algo interesante") → short bounded spoken answer
- [ ] 4.5 Manual E2E: rename model file → Luna degrades to rule replies without crashing; restore afterwards
- [ ] 4.6 Manual E2E: morning vs night activation phrases differ; "descansa" exit still works
- [ ] 4.7 Manual E2E: "Luna, modo charla" → confirmation spoken; "Luna, hola" → model reply; "Luna, modo normal" → confirmation; "Luna, hola" → rule reply
