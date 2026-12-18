## 1. Repo Bootstrap

- [x] 1.1 Initialize `git` repository at repo root and create `.gitignore` (venv, __pycache__, models/, assets/, *.wav, .env, .python-version, .opencode/node_modules), then commit docs + openspec + frozen prototipe as the initial commit
- [x] 1.2 Move `prototipe/models/faster-whisper-base` → `models/` and `prototipe/assets/*.onnx` + `*.bin` → `assets/` at repo root (gitignored)
- [x] 1.3 Create uv project at root (`uv init --package`, Python 3.12), pin `pyproject.toml` to cached versions (faster-whisper==1.2.1, kokoro-onnx==0.5.0, onnxruntime==1.28.0, sounddevice==0.5.6, soundfile==0.14.0, numpy==2.5.1, ctranslate2==4.8.1), run `uv sync --offline`, and verify `kokoro_onnx` + `faster_whisper` import in the new venv

## 2. Domain Layer (pure logic)

- [x] 2.1 Define protocols `VAD`, `STT`, `TTS`, `WakeWordEngine`, plus `VoiceInput` and `WakeWordType` (REMOVED / ACTIVATION_ONLY / ACTIVATION_WITH_INPUT) in `src/luna/domain/`
- [x] 2.2 Implement `normalizer.py` (lowercase, strip punctuation, collapse whitespace) with unittest coverage
- [x] 2.3 Implement `matching.py` (Levenshtein ≤1 + pure-Python metaphone-style phonetic match) with unittest coverage
- [x] 2.4 Implement `router.py` — `Intent`, matchers, handlers (GREETING, TIME, DATE, ECHO, FALLBACK), `Response`; injectable clock for TIME/DATE — with unittest coverage (no wall-clock dependence)

## 3. Voice Layer (implementations)

- [x] 3.1 Port EnergyVAD from prototipe into `src/luna/voice/energy_vad.py` with synthetic-audio unit tests (no mic) covering detect, silence-end, and pre-buffer
- [x] 3.2 Implement `whisper_stt.py` wrapping Faster-Whisper (`transcribe` from numpy audio → transcript)
- [x] 3.3 Implement `kokoro_tts.py` — Kokoro synthesis with `af_heart` + `sounddevice` playback to the default output (with 24 kHz → device-rate numpy fallback)
- [x] 3.4 Implement `wake_whisper.py` — hardened `WakeWordEngine` over a transcript: normalization → non-Latin rejection → position-aware match → exact/fuzzy/phonetic match → confidence gate returning `WakeWordType` + extracted `remaining_text`

## 4. Application + CLI

- [x] 4.1 Implement `app/voice_loop.py` — the state machine (WAIT / RECAPTURE) wiring VAD → STT → classify → router → TTS, including the one-shot path and the "Yes?" prompt path
- [x] 4.2 Implement `src/luna/cli/main.py` and package entry point (`luna` command, config from `config.py`) that starts the voice loop

## 5. Validation

- [x] 5.1 Run the full unittest suite (normalizer, matching, router, VAD synthesis) green in the uv environment
- [ ] 5.2 Manual E2E checklist with real mic + speaker: one-shot "Luna, what time is it?", two-step "Luna" → "Yes?" → "what time is it?", greeting, echo, fallback, and offline operation (Wi-Fi disabled)
- [ ] 5.3 Record observed latency per interaction style, then tune configurable tail-silence (and device overrides) in `config.py` based on the E2E results

## 6. E2E Feedback Fixes

- [x] 6.1 Add Cyrillic transliteration in `matching.py` and use it in `wake_whisper.py` so "лу́на"/"Луна" activate like "Luna"; keep non-transliterable scripts (CJK, Arabic, Hangul) rejected — with unittest coverage
- [x] 6.2 Reposition the confidence gate: `ACTIVATION_ONLY` always activates (no confidence gate); low-confidence `ACTIVATION_WITH_INPUT` commands are not routed — with unittest coverage
- [x] 6.3 Add trailing-silence pad (`TTS_TAIL_PAD_MS = 200`) to `kokoro_tts.py` before playback, via a pure `_pad_tail` helper with a unit test
- [x] 6.4 Run an offline repro battery of wake variants (`"Luna!"`, `"¡Luna!"`, `"LUNA."`, `"луна"`, `"Луна привет"`, `"lula"`, `"lurna"`, CJK) against the engine and confirm all classify correctly
- [ ] 6.5 Re-run the full suite green, then re-run the manual E2E checking the wake variants and that each response is heard to the end; finalize 5.3 based on the observations

## 7. Background Invocation Fix

- [x] 7.1 Update OpenSpec artifacts: spec.md (wake word detected at any position; command is text after the wake word; "Hello Luna" is `ACTIVATION_ONLY`), design.md D5 (anywhere match), tasks.md
- [x] 7.2 Change `wake_whisper.py` to match the wake word at any token position and route only the text that follows it
- [x] 7.3 Update/add unittest coverage (end-of-phrase bare activation, mid-sentence mention, mid-phrase wake with command after), run the offline repro battery including "Arawi, look, come on, Arawi, Luna, why time is it?", and keep the full suite green

## 8. Spanish Language Support

- [x] 8.1 Update OpenSpec artifacts: spec.md ("Interaction language", Spanish default, `¿Dime?`), design.md (D10 Language layer, constraints/non-goals), tasks.md
- [x] 8.2 Set `config.py` to Spanish defaults (`LANG="es"`, `STT_LANG="es"`, `KOKORO_VOICE="ef_dora"`, `KOKORO_LANG="es"`, `PROMPT_TEXT="¿Dime?"`) and add a `language` option to `WhisperSTT`
- [x] 8.3 Refactor `router.py` into per-language `LanguageProfile` (Spanish active: greeting/time/date/echo/fallback in Spanish, 24-hour time, Spanish weekday/month tables without `locale`; English profile retained)
- [x] 8.4 Add `test_router_es.py`, keep `test_router.py` green, run the offline battery with Spanish wake phrases ("luna ¿qué hora es?", "luna hola"), and keep the full suite green with `openspec validate`
- [ ] 8.5 Manual E2E in Spanish: "Luna, ¿qué hora es?" one-shot, "Luna" → "¿Dime?" → "¿qué hora es?", greeting "hola", echo, fallback

## 9. Action Execution (Level 1 Launch Commands)

- [x] 9.1 Update OpenSpec artifacts: spec.md (action execution requirement + scenarios), design.md (D11 action layer), tasks.md
- [x] 9.2 Add `config.py` entries: `TERMINAL`, `BROWSER_LAUNCH`, `FILE_MANAGER_CMD`, `ALLOWED_FOLDER_ROOTS`, `WEB_APPS` (youtube, whatsapp), `FORBIDDEN_WORDS`
- [x] 9.3 Create `domain/actions.py`: `ActionId`, `ActionRequest`, `parse_command` (browser, web app, nvim [+folder], terminal, folder, file manager), `is_forbidden`
- [x] 9.4 Create `tools/executor.py`: fixed argv launch (no shell), param validation (URL whitelist, folder resolution under allowed roots), spoken feedback/refusals, `dry_run` mode
- [x] 9.5 Wire dispatch in `voice_loop.py` (forbidden → command → router) and inject `Executor` in `cli/main.py`
- [x] 9.6 Add `tests/test_actions.py` (phrase parsing + forbidden words) and `tests/test_executor.py` (dry-run argv, invalid/outside-root folder refusal, forbidden refusal), keep the full suite green and `openspec validate`

## 10. Phonetic Tolerance for Action Keywords

- [x] 10.1 Update OpenSpec artifacts: spec.md (keyword robustness scenario), design.md (D11 keyword matching rules), tasks.md
- [x] 10.2 Add `_token_matches` (exact → fuzzy ≤1 → phonetic, accent-stripped, minimal length) to `domain/actions.py` for object keywords; trigger verbs use an explicit variant set with no fuzzy matching; `is_forbidden` stays exact
- [x] 10.3 Add unittest coverage (esplorador/archibos, yutube, navagador, neovin, ábreme/abra variants, "sobre el navegador" → no action), keep the full suite green, run the offline battery and `openspec validate`

## 11. Home-wide Folder Access

- [x] 11.1 Update OpenSpec artifacts: spec.md (home-wide folder access requirement + scenarios), design.md (D12), tasks.md
- [x] 11.2 Change `config.py`: `ALLOWED_FOLDER_ROOTS` defaults to `Path.home()`, add `FOLDER_SKIP_HIDDEN = True` and `FOLDER_INDEX_TTL_SECONDS = 60`
- [x] 11.3 Rewrite folder resolution in `tools/executor.py`: cached recursive index (`os.walk`, skip + don't descend into dot-prefixed entries, skip symlinked dirs), exact canonical-name matching with shallowest-depth preference (real `~/Work` beats deep-tool homonyms), zero matches → "No encontré la carpeta …", same-depth homonyms → ambiguity refusal; drop the substring fallback
- [x] 11.4 Add unittest coverage (nested folder, hidden folder excluded, homonym ambiguity at same depth, shallowest homonym wins, symlinked folder excluded, TTL refresh), keep the full suite green and `openspec validate`

## 12. Unclear-Command Reprompt and Fuzzy Folder Resolution

- [x] 12.1 Update OpenSpec artifacts: spec.md (unclear-command reprompt + fuzzy folder resolution scenarios), design.md (D13), tasks.md
- [x] 12.2 Add `WakeWordType.ACTIVATION_UNSURE` in `domain/wake_word.py` (wake heard, command present but low STT confidence)
- [x] 12.3 `voice/wake_whisper.py`: return `ACTIVATION_UNSURE` (keeping `remaining_text`) instead of silent `REMOVED` when a command fails the confidence gate
- [x] 12.4 `domain/router.py`: `LanguageProfile` gains `prompt_variants` + `unsure_variants` (Spanish plural; English retained); expose both via `Router`
- [x] 12.5 `app/voice_loop.py`: injectable variant picker (default random), `ACTIVATION_UNSURE` prompts to repeat, reprompt in RECAPTURE, no silent drops
- [x] 12.6 `domain/actions.py`: extract shared `token_matches` into `domain/matching.py` and reuse it
- [x] 12.7 `tools/executor.py`: folder lookup accepts exact/fuzzy(≤1)/phonetic canonical matches (min target length guard), applying the same shallowest-depth rule (tie → ambiguity refusal)
- [x] 12.8 Add unittest coverage (UNSURE on low confidence, variants present, "música" → Music, ambiguous/not-found kept), run the full suite + offline battery and `openspec validate`