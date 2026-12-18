## Why

Phase 0 validated the voice perception pipeline (microphone → VAD → STT → wake word) but each piece runs as an isolated script: there is no loop that wakes, listens for a follow-up, responds, and speaks back. Phase 1 closes the gap and delivers the first end-to-end voice interaction cycle, establishing the replaceable-component architecture that Luna needs before any LLM is introduced. Everything must work offline (no Wi-Fi; no downloads above ~100MB), with Python 3.12 managed by uv.

## What Changes

- Introduce a proper Python package `src/luna/` (uv-managed, Python 3.12) with domain/voice/app/cli layers, replacing the flat prototype scripts as the source of truth.
- Add the **voice interaction loop**: a state machine (WAIT → capture → classify → respond → speak) that supports both one-shot commands ("Luna, what time is it?") and two-step activation ("Luna" → "Yes?" → command).
- Add a **structured voice input model** (`VoiceInput`: raw_audio, transcript, wake_word_detected, remaining_text) produced by wake-word classification with three outcomes: `REMOVED`, `ACTIVATION_ONLY`, `ACTIVATION_WITH_INPUT`.
- Add a **mini intent router** (deterministic, no LLM) with Level-0 informational intents (greeting, time, date, echo, fallback) — the seam where an LLM will later propose but the Kernel decides.
- **Harden wake-word matching** offline: Cyrillic-aware matching (transliterates the spoken "Luna" when Whisper renders it as "лу́на"), rejection of non-transliterable scripts, position-aware matching, fuzzy (Levenshtein ≤1) and phonetic fallback, and a confidence gate applied to command routing only. A dedicated acoustic detector (openWakeWord/Vosk) is explicitly deferred behind the `WakeWordEngine` interface.
- Integrate **TTS playback** through the speaker (Kokoro stays with `af_heart`), completing the audio output path.
- Repo hygiene: `git init`, `.gitignore`, move models/assets to repo root (`models/`, `assets/`).
- Language of interaction for this phase: **English only** (Whisper may still transcribe multilingual text, but responses and wake match are English).
- `prototipe/` is kept intact as a legacy archive; no further development happens there.

## Capabilities

### New Capabilities
- `voice-interaction`: The end-to-end spoken interaction capability — wake-word classification, capture semantics, the interaction loop state machine, deterministic intent routing for Level-0 information requests, and spoken output. This capability is intentionally LLM-free for this phase.

### Modified Capabilities
_None_ (no existing specs defined yet).

## Impact

- **Code**: New `src/luna/` package added at repo root; `prototipe/` frozen as legacy. No existing product code is modified.
- **Dependencies** (all already cached in uv, no network needed): `faster-whisper 1.2.1`, `kokoro-onnx 0.5.0`, `onnxruntime 1.28.0`, `sounddevice 0.5.6`, `soundfile 0.14.0`, `numpy 2.5.1`, `ctranslate2 4.8.1`; dev tests with stdlib `unittest`.
- **Assets**: `faster-whisper-base` and Kokoro ONNX+voices move from `prototipe/` to repo-root `models/` and `assets/` (gitignored).
- **Systems**: Requires PipeWire/ALSA mic input and speaker output; offline operation only.
- **Tooling**: `git` repository initialized; `uv` project at repo root pinning Python 3.12.13.
