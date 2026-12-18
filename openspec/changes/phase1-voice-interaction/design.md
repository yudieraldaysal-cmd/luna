## Context

Phase 0 validated the perception pipeline as isolated scripts (`energy_vad.py`, `wake_word_loop.py`, `first_words.py` on top of Faster-Whisper, Kokoro, an energy VAD, and a normalization-based wake matcher). There is no loop, no playback, no structure. See proposal.md — Why for the phase motivation.

Constraints shaping this design:

- **Fully offline.** No Wi-Fi; nothing larger than ~100MB can be downloaded. `~/.cache/uv` already contains CPython 3.12.13 and wheels for every required dependency, so `uv sync --offline` is the only allowed install path.
- **Python 3.12** (matches `LUNA_project_context.md`), managed by uv (the current `prototipe/venv` is drift — it runs 3.14 and lacks `kokoro_onnx`).
- **No LLM in this phase.** The response layer is deterministic. This is the seam where, later, "the model proposes, the Kernel decides".
- **Configurable interaction language**: English-first was re-scoped by user decision to Spanish-first; the interaction language is a config value (`config.LANG`), not hard-coded. Whisper may still transcribe other languages but the active operating language is Spanish by default.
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
- Non-English responses; languages other than the configured one (Spanish is the configured default).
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
│   ├── kokoro_tts.py  #   Kokoro + sounddevice playback (config voice)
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

1. **Normalize** (lowercase, strip punctuation, collapse whitespace).
2. **Transliterate Cyrillic** — Whisper often renders the spoken "Luna" as "лу́на"; a Cyrillic→Latin map lets the same word be recognized instead of rejected. **Reject non-transliterable scripts** (CJK, Arabic, Hangul) so only scripts that can actually spell the wake word are accepted.
3. **Anywhere match** — the wake word is matched at any token position, because Luna runs in the background and must detect an invocation even mid-phrase ("Arawi, look, come on, Arawi, Luna, why time is it?"). The routed command is everything strictly after the wake word; text before it is ignored as ambient speech. A bare mid-sentence mention (nothing after the wake word) becomes `ACTIVATION_ONLY`. This deliberately drops the earlier position-aware restriction (wake at start/end only): for a background assistant any mention is an invocation.
4. **Exact word match first**; then **fuzzy** (Levenshtein distance ≤ 1) covering "lula"/"lurna"; then **phonetic** fallback (a small metaphone-style hasher implemented in pure Python, no dependency) for near-homophones.
5. **Confidence gate** — previously applied to every classification, which suppressed legitimate short wake utterances (low `avg_logprob`). Now the gate applies **only to `ACTIVATION_WITH_INPUT`** (command routing): a doubtful command is not acted on. `ACTIVATION_ONLY` is never confidence-gated, because a misheard bare wake only costs a short "Yes?" prompt.

A dedicated acoustic engine would implement the same `WakeWordEngine` protocol later; no redesign needed.

### D6. Dependency & environment pinning (offline)

`pyproject.toml` pins to exactly the versions already in `~/.cache/uv`:
`faster-whisper==1.2.1`, `kokoro-onnx==0.5.0`, `onnxruntime==1.28.0`, `sounddevice==0.5.6`, `soundfile==0.14.0`, `numpy==2.5.1`, `ctranslate2==4.8.1`. `requires-python = ">=3.12,<3.14"` so uv resolves to its cached CPython 3.12.13. Dev-only tests use stdlib `unittest` (pytest is not in the cache). `uv sync --offline` is the only setup command.

**Rationale:** jitter-free, reproducible builds with no network. Rejected alternative: mirroring `prototipe`'s Python 3.14 env — contradicts the documented 3.12 decision and risks wheel/site incompatibilities.

### D7. TTS output path

Playback with `sounddevice` (PortAudio) at the Kokoro sample rate (24 kHz for Kokoro voices), writing directly to the default output device (no intermediate WAV file). A short trailing-silence pad (`TTS_TAIL_PAD_MS`, default 200) is appended before playback so devices do not cut off the final samples (`sd.wait()` can otherwise return before the tail is heard). If the device rejects 24 kHz, resample to the device's default rate with a small numpy interpolation fallback (padding applied after resampling too). The voice is config-driven (Spanish default `ef_dora`, per user decision).

### D8. Asset layout & legacy handling

`prototipe/models/faster-whisper-base` → repo-root `models/`; `prototipe/assets/*.onnx/*.bin` → repo-root `assets/`. Both are gitignored. `prototipe/` remains frozen. `~/kokoro-test/` (an unrelated duplicate) is ignored and not part of this project.

### D9. VCS bootstrap

`git init` at repo root + `.gitignore` covering `venv/`, `__pycache__/`, `models/`, `assets/`, `*.wav`, `.python-version`, `.env`, and the `.opencode/node_modules`. First commit captures docs + openspec + frozen prototype.

### D10. Language layer

Luna's interaction language is configurable and defaults to Spanish (`config.LANG = "es"`). The language is propagated per layer instead of being hard-coded: Whisper is forced to `config.STT_LANG` to improve transcription accuracy for the active language; Kokoro uses `config.KOKORO_VOICE = "ef_dora"` with `config.KOKORO_LANG = "es"`; the confirmation prompt is `config.PROMPT_TEXT = "¿Dime?"`.

The deterministic router is refactored into per-language profiles (`LanguageProfile`): keyword sets, fallback texts, and time/date formatting are defined per language. Spanish time uses 24-hour format ("Son las %H:%M") and dates are built from pure Spanish weekday/month tables (no `locale` dependency, so the process environment is unchanged). The Spanish profile is active by default; the English profile is retained for testability and so the language can be switched back with a one-line config change. The operating system is monolingual per its configuration — it does not auto-detect or mix languages during routing.

### D11. Action layer (Level 1 launch commands)

Follows the constitution ("the model may propose, the permission system decides and executes"): a small action layer that replaces the router for launch commands and never lets free-form text reach a shell.

- **Domain** (`domain/actions.py`, pure): `ActionId` enum, frozen `ActionRequest(id, params)`, `parse_command(text) -> ActionRequest | None` (Spanish keyword matching, accent-normalized) and `is_forbidden(text) -> bool` over the `FORBIDDEN_WORDS` set. No I/O.
- **Tools** (`tools/executor.py`, infrastructure): `Executor.perform(request) -> feedback_text`. Executes only fixed argv lists via `subprocess.Popen([...], start_new_session=True, stdout/stderr=DEVNULL)`, never `shell=True`. Independently re-validates: allowed action id, URL from the `WEB_APPS` whitelist, folder path resolved (canonical-exact, home-wide — see D12) and verified to exist before launching. Any failure yields a spoken refusal. `dry_run` mode records argv for tests without spawning processes.
- **Command map** (config-driven, omarchy-integrated): default browser → `omarchy launch browser`; web app → `omarchy launch webapp <url>` (same command as the user's Hyprland keybindings); Neovim/terminal-at-folder → `alacritty --working-directory <path> [-e nvim]`; GUI file manager (only on explicit request) → `xdg-open <path>`. All terminal work is the default; the file-manager GUI is the exception.
- **Dispatch order** in `voice_loop._respond`: forbidden check → `parse_command`/executor → router. The executor is injectable (optional) so the loop stays testable without spawning processes.
- **Defense in depth**: (1) no action exists outside the whitelist; (2) URLs and paths are validated before launch; (3) `FORBIDDEN_WORDS` covers the entire destructive/admin category and is checked before parsing; (4) the executor re-checks everything.
- **Keyword robustness**: action keywords are matched like the wake word — exact → fuzzy (Levenshtein ≤ 1) → phonetic (consonant-skeleton insertion), normalized without accents and with a minimum keyword length guard, so STT mis-transcriptions ("esplorador", "yutube", "archibos") still map to the canonical action/parameters. The trigger verb is deliberately matched against an explicit variant set (`abre/abrir/abra/ábreme/lanza/lanzar`) with no fuzzy matching, to stop innocent phrases ("sobre el navegador") from firing actions; `FORBIDDEN_WORDS` stays exact — a mis-heard destructive word simply never executes.

### D12. Home-wide folder resolution

The folder/terminal/Neovim/file-manager actions resolve names anywhere under the **home directory** (`ALLOWED_FOLDER_ROOTS` defaults to `Path.home()`), so any folder the user can click in a file manager is reachable by voice ("abre la carpeta work" opens `~/Work`, "abre la carpeta tries" opens `~/Work/tries`). Because home holds tens of thousands of directories, resolution is index-based and cached, not a fresh scan per command:

- **Index** — built with `os.walk(followlinks=False)` per allowed root, mapping canonical folder name → list of paths. Canonical = lowercase, accent-free, punctuation-free (same `_canonical` as today).
- **Hidden exclusion** — any entry whose name starts with `.` is skipped and **not descended into**, so `.cache/.local/.config` never appear nor are scanned.
- **Exact canonical match with depth preference** — among canonical-name homonyms, the shallowest match wins (so real `~/Work` beats a same-named folder deep under `android-sdk`); when multiple homonyms share that shallowest depth, no resolution occurs and the executor speaks a distinct ambiguity refusal ("Hay varias carpetas llamadas …") and nothing is launched. Zero matches keep the existing "No encontré la carpeta …" refusal. The old substring fallback is dropped deliberately: with ~32k directories a substring would match too broadly and cause constant refusals.
- **Cache** — the index lives in memory and is rebuilt at most every `FOLDER_INDEX_TTL_SECONDS = 60` (on first use and when the TTL expires), so a folder created after startup becomes reachable within a minute without restarting. Construction of the ~32k-directory index takes ≈0.5–2 s on first use.

### D13. Unclear-command reprompt and fuzzy folder resolution

Two real-world failures surfaced in E2E use: Luna sometimes said nothing after a wake word (a low-confidence whole-utterance STT mean dropped below the gate, turning a detected command into a silent `REMOVED`), and voice-typical names like "música" did not resolve to an on-disk `Music`.

- **`ACTIVATION_UNSURE`** — a new `WakeWordType`: the wake word was heard and a command is present, but STT confidence is too low to execute. The engine returns it (keeping `remaining_text`) instead of `REMOVED`, so the loop never silently drops a detected invocation. In `WAIT` it speaks a *repeat request* and enters `RECAPTURE`; in `RECAPTURE` the same two states re-prompt rather than execute, and a follow-up utterance without a wake word is routed directly. Safety is unchanged: a doubtful command is never executed.
- **Varied prompts** — `LanguageProfile` gains `prompt_variants` and `unsure_variants` (Spanish plural lists; English retained for tests), exposed through `Router`. `VoiceLoop` selects one via an injectable picker (default `random.choice`), so neither the activation prompt nor the repeat request is always the same sentence.
- **Fuzzy/phonetic folder resolution** — the executor's lookup, previously canonical-exact only, now accepts a candidate whose canonical name matches the request by exact, fuzzy (Levenshtein ≤ 1), or phonetic comparison, guarded by a minimum requested-name length (so short, generic names do not match broadly). The existing shallowest-depth rule is unchanged: the single shallowest match wins, ties at the shallowest depth are a spoken ambiguity refusal, zero matches are a not-found refusal. This makes `musica` ↔ `Music` resolve (1 edit and equal consonant skeleton `msc`).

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