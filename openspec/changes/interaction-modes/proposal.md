## Why

Phase 1 delivers a working end-to-end voice loop with two-step activation ("Luna" → "¿Dime?" → command) and one-shot commands ("Luna, qué hora es?"). However, the current state machine returns to WAIT (requiring a wake word) after every response. The user wants two persistent interaction modes: BACKGROUND (wake word required for every interaction) and FOREGROUND (after activation, Luna remains available for subsequent interactions without requiring the wake word again, until the user explicitly says "descansa").

## What Changes

- Introduce `InteractionMode` enum (`BACKGROUND` / `FOREGROUND`) in `domain/` — pure, testable.
- Extend `VoiceLoop` to carry the mode and dispatch captures accordingly:
  - BACKGROUND: existing WAIT/RECAPTURE behavior (wake word required)
  - FOREGROUND: captures route without wake word (RECAPTURE semantics persisted)
- Transition to FOREGROUND only on `ACTIVATION_WITH_INPUT` (one-shot command with wake word)
- `ACTIVATION_ONLY` (bare "Luna") stays single-turn: prompt → command → response → then FOREGROUND
- `ACTIVATION_UNSURE` (low STT confidence) never transitions to FOREGROUND; reprompt only
- Exit from FOREGROUND: normalized "descansa" → speak "claro, te espero" → BACKGROUND
- No special aliases for exit (wake-word stripping naturally reduces "luna descansa" to "descansa")
- Config additions: `FOREGROUND_EXIT_WORDS`, `FOREGROUND_EXIT_TTS`, `FOREGROUND_CONFIRM_TTS`
- Zero changes to VAD, STT, wake-word, normalizer, matching, router, actions, executor, TTS

## Capabilities

### New Capabilities
- `interaction-modes`: Persistent BACKGROUND/FOREGROUND interaction modes that control wake-word requirement for follow-up utterances, with explicit "descansa" exit.

### Modified Capabilities
- None (no existing spec-level behavior changes; the underlying voice-interaction capability keeps its requirements)

## Impact

- **Code**: `domain/interaction_mode.py` (new), `domain/wake_word.py` (add exit command check), `app/voice_loop.py` (mode dispatch), `config.py` (new tunables), `cli/main.py` (no logic change)
- **Dependencies**: None new; reuses existing `normalizer` and `matching`
- **Assets**: None
- **Systems**: Offline operation unchanged
- **Testing**: Unit tests for mode transitions and exit detection; manual E2E for foreground persistence