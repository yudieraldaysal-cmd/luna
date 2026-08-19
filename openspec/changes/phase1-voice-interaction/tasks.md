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

- [ ] 3.1 Port EnergyVAD from prototipe into `src/luna/voice/energy_vad.py` with synthetic-audio unit tests (no mic) covering detect, silence-end, and pre-buffer
- [ ] 3.2 Implement `whisper_stt.py` wrapping Faster-Whisper (`transcribe` from numpy audio → transcript)
- [ ] 3.3 Implement `kokoro_tts.py` — Kokoro synthesis with `af_heart` + `sounddevice` playback to the default output (with 24 kHz → device-rate numpy fallback)
- [ ] 3.4 Implement `wake_whisper.py` — hardened `WakeWordEngine` over a transcript: normalization → non-Latin rejection → position-aware match → exact/fuzzy/phonetic match → confidence gate returning `WakeWordType` + extracted `remaining_text`

## 4. Application + CLI

- [ ] 4.1 Implement `app/voice_loop.py` — the state machine (WAIT / RECAPTURE) wiring VAD → STT → classify → router → TTS, including the one-shot path and the "Yes?" prompt path
- [ ] 4.2 Implement `src/luna/cli/main.py` and package entry point (`luna` command, config from `config.py`) that starts the voice loop

## 5. Validation

- [ ] 5.1 Run the full unittest suite (normalizer, matching, router, VAD synthesis) green in the uv environment
- [ ] 5.2 Manual E2E checklist with real mic + speaker: one-shot "Luna, what time is it?", two-step "Luna" → "Yes?" → "what time is it?", greeting, echo, fallback, and offline operation (Wi-Fi disabled)
- [ ] 5.3 Record observed latency per interaction style, then tune configurable tail-silence (and device overrides) in `config.py` based on the E2E results