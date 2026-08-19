## Context

Phase 0 validated the perception pipeline as isolated scripts (`energy_vad.py`, `wake_word_loop.py`, `first_words.py` on top of Faster-Whisper, Kokoro, an energy VAD, and a normalization-based wake matcher). There is no loop, no playback, no structure. See proposal.md — Why for the phase motivation.

Constraints shaping this design:

- **Fully offline.** No Wi-Fi; nothing larger than ~100MB can be downloaded. `~/.cache/uv` already contains CPython 3.12.13 and wheels for every required dependency, so `uv sync --offline` is the only allowed install path.
- **Python 3.12** (matches `LUNA_project_context.md`), managed by uv (the current `prototipe/venv` is drift — it runs 3.14 and lacks `kokoro_onnx`).
- **No LLM in this phase.** The response layer is deterministic. This is the seam where, later, "the model proposes, the Kernel decides".
- **English-only interaction** for now; Whisper may still transcribe other languages but the wake match and responses are English.
- **No new downloads**: no acoustic wake-word model (openWakeWord/Vosk) can be fetched, so the acoustic detector remains interface-shaped but unimplemented.

## Goals / Non-Goals

**Goals:**

- A single `luna` entry that runs an audible end-to-end voice loop offline.
- Replaceable components: VAD, STT, TTS, and wake-word engine behind explicit domain interfaces.
- Pure, hardware-free logic (normalization, matching, routing, classification) in `domain/`, fully unit-testable with stdlib `unittest`.
- Wake-word robustness improvements that require zero new dependencies.
- One-shot commands ("Luna, what time is it?") resolved in a single STT pass.

**Non-Goals:**

- Acoustic wake-word detector (openWakeWord/Vosk) — deferred behind `WakeWordEngine`.
- Any LLM integration, memory, kernel, permission engine, or system actions (Level > 0).
- Voice activity beyond a basic energy VAD (Silero VAD deferred).
- Non-English responses; Spanish and other languages.
- Persistent background service, proactivity, GUI.
- Changes to `prototipe/` (frozen legacy archive).

## Decisions

### D1. Package layout — `src/luna/` with layered modules

```
src/luna/
├── config.py          # centralized paths + tunables (sample rate, thresholds, voice)
├── domain/            # pure logic + interfaces; no I/O, no audio libs
│   ├── vad.py         #   protocol VAD
│   ├── stt.py         #   protocol STT
│   ├── tts.py         #   protocol TTS
│   ├── wake_word.py   #   WakeWordType, VoiceInput, protocol WakeWordEngine
│   ├── normalizer.py  #   text cleanup
│   ├── matching.py    #   fuzzy + phonetic match (pure, no deps)
│   └── router.py      #   intents, matchers, handlers → Response
├── voice/             # concrete implementations (audio I/O)
│   ├── energy_vad.py  #   port of Phase 0 EnergyVAD
│   ├── whisper_stt.py #   Faster-Whisper implementation
│   ├── kokoro_tts.py  #   Kokoro + sounddevice playback (af_heart)
│   └── wake_whisper.py#   Whisper-based WakeWordEngine with hardened matching
├── app/
│   └── voice_loop.py  #   interaction state machine (orchestrator)
└── cli/
    └── main.py        #   `luna` entry point
tests/                 # unittest, no real audio/hardware
models/  assets/       # at repo root, gitignored
prototipe/             # legacy, frozen
```

**Rationale:** mirrors `LUNA_architecture.md` (modularity, replaceable services, model independence) and keeps the AGENTS.md clean-separation rule (domain has zero infra/UI imports). Alternative rejected: growing the flat `prototipe/` scripts into production code — no interface seams, untestable.

### D2. Domain model for wake classification

```python
class WakeWordType(enum.Enum):
    REMOVED = auto()              # no wake word detected
    ACTIVATION_ONLY = auto()      # wake word only, no command
    ACTIVATION_WITH_INPUT = auto()# wake word + command text

@dataclass(frozen=True)
class VoiceInput:
    raw_audio: np.ndarray         # audio captured by the VAD
    transcript: str               # normalized full transcription
    wake_word_detected: bool      # True iff type != REMOVED
    remaining_text: str           # transcript minus the wake word
```

`WakeWordEngine.analyze(transcript) -> WakeWordType` decides the type; the audio layer attaches `raw_audio`; `remaining_text` is computed by removing the matched wake occurrence. **Rationale:** the router should only ever see clean intent text. This directly encodes the user-specified decision that wake results be `activation_only | activation_with_input`.

### D3. Interaction loop — state machine

```
            ┌───────────────────── discard (only in WAIT) ─────────────────────┐
            ▼                                                                  │
 WAIT ─capture→ STT ───► classify:                                            │
   │          │            ├ REMOVED ──────────────────────────────────────────┘
   │          │            ├ ACTIVATION_ONLY ──► SPEAK("Yes?") ──► RECAPTURE
   │          │            └ WITH_INPUT ──► ROUTER(remaining_text) ──► SPEAK ──► back to WAIT
   ▼          ▼
 RECAPTURE ─capture→ STT ──► classify:  (session already active)
                        ├ REMOVED ──────────► ROUTER(transcript) ──► SPEAK ──► WAIT
                        └ ACTIVATION_* ──────► ROUTER(remaining_text) ──► SPEAK ──► WAIT
```

Key property: in WAIT, `REMOVED` discards the audio; in RECAPTURE (session active), `REMOVED` is normal — the user's follow-up carries no wake word, so the full transcript is routed. This preserves the one-shot optimization (one Whisper pass when the command rides the wake utterance).

**Rationale:** simplest control flow that supports both interaction styles from `LUNA_project_context.md` §28 while eliminating the redundant second STT pass for chained commands.

### D4. Mini router (deterministic, Level 0 only)

- `router.py` defines `Intent` (name), a matcher (keyword/regex predicate), and a handler returning a `Response` (text + intent metadata).
- Phase 1 intents: `GREETING`, `TIME`, `DATE`, `ECHO`, `FALLBACK`.
- TIME/DATE handlers take an injectable clock `() -> datetime` so tests never depend on the wall clock.
- The framework (intent → matcher → handler → response) is the seed of the future action system where an LLM proposes and the Kernel decides.

**Rationale:** follows the manifest ("the right tool for each problem" — most Phase 1 requests don't need an LLM) while establishing the routing seam.

### D5. Wake-word hardening (dependency-free)

Pipeline inside `wake_whisper.py`, after STT produces a transcript:

1. Normalize (lowercase, strip punctuation, collapse whitespace).
2. **Reject non-Latin scripts** — drops the Cyrillic false positive "лу́на".
3. **Position-aware match** — the wake word must occur at the start or end of the utterance (typical wake-word pattern), reducing mid-sentence false positives ("the luna is beautiful").
4. **Exact word match first**; then **fuzzy** (Levenshtein distance ≤ 1) covering "lula"/"lurna"; then **phonetic** fallback (a small metaphone-style hasher implemented in pure Python, no dependency) for near-homophones.
5. **Confidence gate** — the Whisper segment average logprob threshold (tunable in `config.py`) suppresses low-confidence detections.

A dedicated acoustic engine would implement the same `WakeWordEngine` protocol later; no redesign needed.

### D6. Dependency & environment pinning (offline)

`pyproject.toml` pins to exactly the versions already in `~/.cache/uv`:
`faster-whisper==1.2.1`, `kokoro-onnx==0.5.0`, `onnxruntime==1.28.0`, `sounddevice==0.5.6`, `soundfile==0.14.0`, `numpy==2.5.1`, `ctranslate2==4.8.1`. `requires-python = ">=3.12,<3.14"` so uv resolves to its cached CPython 3.12.13. Dev-only tests use stdlib `unittest` (pytest is not in the cache). `uv sync --offline` is the only setup command.

**Rationale:** jitter-free, reproducible builds with no network. Rejected alternative: mirroring `prototipe`'s Python 3.14 env — contradicts the documented 3.12 decision and risks wheel/site incompatibilities.

### D7. TTS output path

Playback with `sounddevice` (PortAudio) at the Kokoro sample rate (24 kHz for `af_heart`), writing directly to the default output device (no intermediate WAV file). If the device rejects 24 kHz, resample to the device's default rate with a small numpy interpolation fallback. Kokoro stays at `af_heart` (user decision).

### D8. Asset layout & legacy handling

`prototipe/models/faster-whisper-base` → repo-root `models/`; `prototipe/assets/*.onnx/*.bin` → repo-root `assets/`. Both are gitignored. `prototipe/` remains frozen. `~/kokoro-test/` (an unrelated duplicate) is ignored and not part of this project.

### D9. VCS bootstrap

`git init` at repo root + `.gitignore` covering `venv/`, `__pycache__/`, `models/`, `assets/`, `*.wav`, `.python-version`, `.env`, and the `.opencode/node_modules`. First commit captures docs + openspec + frozen prototype.

## Risks / Trade-offs

- **Latency perception** — the energy VAD keeps a ~1.5 s trailing-silence tail before transcription begins; a two-step activation adds a second capture. → Mitigation: one-shot path avoids a second STT pass; tail-silence is a tunable in `config.py` (can drop toward ~1.0 s in RECAPTURE); Silero VAD is the deferred, cleaner fix.
- **Wake-word robustness ceiling** — phonetic/fuzzy matching reduces but cannot eliminate misactivations from an STT-based detector. → Mitigation: confidence gate + position rule; the `WakeWordEngine` seam lets a future acoustic detector drop in without redesign.
- **Offline install brittleness** — if a cached wheel is missing, `uv sync --offline` fails. → Mitigation: all dependency versions were verified present in the cache; if one fails, the blocking package and exact pinned version will be reported and adjusted against the cache before proceeding.
- **False activation causing unexpected speech** — responding aloud to a misheard wake word is mildly invasive. → Mitigation: response is short ("Yes?"), and only one-shot inputs with a non-empty command trigger full responses.
- **Playback/mic devices** — PipeWire/ALSA routing can change default devices. → Mitigation: `config.py` exposes device overrides; manual E2E checklist validates both mic and speaker.

## Migration Plan

No existing production system to migrate. The prototype stays untouched; the package and its environment are new. Rollback = not starting the `luna` entry; `prototipe/` remains the last known-good harness.

## Open Questions

- Whether the RECAPTURE tail-silence should also shorten to ~1.0 s or hold 1.5 s is an empirical UX call that can be tuned after the first manual E2E run without touching the design, specs, or task breakdown.