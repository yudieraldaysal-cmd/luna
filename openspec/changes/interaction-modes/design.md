## Context

Phase 1 (`phase1-voice-interaction`) implements a working voice loop with state machine `WAIT`/`RECAPTURE`. In `WAIT` (background), wake word is required; `REMOVED` discards audio. In `RECAPTURE` (after bare activation), the next utterance is routed without wake word — but this lasts exactly one turn before returning to `WAIT`. The user wants a persistent `FOREGROUND` mode that keeps this "no wake word needed" behavior until an explicit "descansa" command.

Constraints from proposal:
- Zero changes to VAD, STT, wake-word, normalizer, matching, router, actions, executor, TTS
- Mode is ephemeral (no persistence, no memory subsystem)
- Spanish-first interaction language

## Goals / Non-Goals

**Goals:**
- Minimal, testable mode logic in `domain/` (pure functions + enum)
- VoiceLoop dispatch by mode reusing existing `_capture` / `_respond`
- `ACTIVATION_WITH_INPUT` → immediate FOREGROUND
- `ACTIVATION_ONLY` → single-turn prompt/command/response → FOREGROUND
- `ACTIVATION_UNSURE` → never enters FOREGROUND
- Exit: normalized exact "descansa" → "claro, te espero" → BACKGROUND
- Config-driven phrases (exit word, entry confirm, exit confirm)

**Non-Goals:**
- Persistent mode across restarts (requires memory subsystem)
- Timeout-based background transition
- LLM reasoning, proactive behavior, new permissions
- Acoustic wake-word detector (deferred behind existing interface)

## Decisions

### D1. `InteractionMode` enum in `domain/interaction_mode.py`

```python
class InteractionMode(enum.Enum):
    BACKGROUND = enum.auto()
    FOREGROUND = enum.auto()
```

Pure, no dependencies. Single source of truth for mode semantics.

### D2. Exit detection: pure function `is_exit_command(text)` in `domain/wake_word.py`

Reuses existing `normalizer.normalize()` + exact match against configured tuple `FOREGROUND_EXIT_WORDS`. No fuzzy/phonetic matching (consistent with D11 action trigger verbs). Wake-word stripping naturally handles "luna descansa" → "descansa".

```python
def is_exit_command(text: str, exit_words: tuple[str, ...]) -> bool:
    normalized = normalize(text)
    return normalized in {normalize(w) for w in exit_words}
```

Unit-testable, zero I/O.

### D3. VoiceLoop mode dispatch

Add `self._mode: InteractionMode` initialized to `BACKGROUND`. Refactor `run()` loop:

```
while True:
    if self._mode is InteractionMode.BACKGROUND:
        self._wait_cycle()  # existing logic, but on ACTIVATION_WITH_INPUT → _enter_foreground()
    else:
        self._foreground_cycle()  # RECAPTURE-like: any utterance → respond → stay
```

- `_wait_cycle()`: on `ACTIVATION_WITH_INPUT` → `_respond()` → `_enter_foreground()`
- `_wait_cycle()`: on `ACTIVATION_ONLY` → prompt ("claro, te espero") → `_recapture_then_foreground()`
- `_recapture_then_foreground()`: capture → classify → `_respond()` → `_enter_foreground()`
- `_foreground_cycle()`: capture → classify → exit check → `_respond()` → loop
- `_enter_foreground()`: `self._mode = InteractionMode.FOREGROUND`

This keeps the existing WAIT/RECAPTURE paths intact and adds a persistent foreground loop.

### D4. Config additions in `config.py`

```python
FOREGROUND_EXIT_WORDS = ("descansa",)
FOREGROUND_EXIT_PHRASES = ("Claro, te espero.", "De acuerdo, hasta luego.")
```

Spanish defaults. Per user decision, both phrases are exit responses (picked randomly via the existing variant-picker pattern); there is no separate entry confirmation — the `ACTIVATION_ONLY` path keeps using the existing `prompt_variants` ("¿Dime?" etc.).

### D5. Exit TTS in foreground cycle

In `_foreground_cycle()`, the routed text (remaining_text if wake detected, else full transcript) is checked with `is_exit_command` BEFORE any other handling — exiting is safe (it only reverts to BACKGROUND), so even a doubtful "descansa" exits:

```python
if is_exit_command(text, config.FOREGROUND_EXIT_WORDS):
    self._tts.speak(self._picker(config.FOREGROUND_EXIT_PHRASES))
    self._mode = InteractionMode.BACKGROUND
    return
```

No special alias exists: "luna descansa" reaches the check already reduced to "descansa" by wake-word stripping (`ACTIVATION_WITH_INPUT` → remaining_text).

## Risks / Trade-offs

- **[Risk]** False `ACTIVATION_WITH_INPUT` from misheard ambient speech → unwanted FOREGROUND entry → Luna interprets conversation as commands.  
  **Mitigation**: Entry only on `WITH_INPUT` (command present), not bare activation. STT confidence gate on command already exists (`ACTIVATION_UNSURE`). Further mitigation: future acoustic wake-word detector.

- **[Risk]** Exit phrase "descansa" could appear in normal conversation in foreground.  
  **Mitigation**: Exact normalized match only (no fuzzy), low probability of accidental "descansa" as standalone utterance. Configurable if needed.

- **[Risk]** Mode state lost on restart.  
  **Mitigation**: By design — ephemeral mode avoids memory subsystem dependency. Acceptable for MVP.

## Migration Plan

No existing production system. New change, additive only. Rollback = don't start the mode logic (feature flag or config). `phase1-voice-interaction` continues unaffected; this change builds on its artifacts.

## Open Questions

- If future language profiles need different exit words (e.g., "sleep" for English). Config tuple handles it; no code change.