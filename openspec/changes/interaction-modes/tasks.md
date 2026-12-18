## 1. Domain Layer

- [x] 1.1 Create `src/luna/domain/interaction_mode.py` with `InteractionMode` enum (BACKGROUND, FOREGROUND)
- [x] 1.2 Add `is_exit_command(text, exit_words)` to `src/luna/domain/wake_word.py` (or a more suitable location like a new `matching.py` if refactoring, but for now let's stick to the plan)
- [x] 1.3 Add unit tests for `is_exit_command` and mode transition logic in a new `tests/test_interaction_modes.py`

## 2. Infrastructure & Config

- [x] 2.1 Add `FOREGROUND_EXIT_WORDS` and `FOREGROUND_EXIT_PHRASES` to `src/luna/config.py` with Spanish defaults
- [x] 2.2 Verify existing `normalizer` and `matching` are sufficient for exit detection

## 3. Application Layer (VoiceLoop)

- [x] 3.1 Initialize `self._mode = InteractionMode.BACKGROUND` in `VoiceLoop.__init__`
- [x] 3.2 Refactor `VoiceLoop.run` to dispatch based on `self._mode`
- [x] 3.3 Implement `_foreground_cycle()` in `VoiceLoop` with exit detection and RECAPTURE-like routing
- [x] 3.4 Update `_wait_cycle()` to transition to `FOREGROUND` on `ACTIVATION_WITH_INPUT`
- [x] 3.5 Update `_wait_cycle()` (or `_recapture_cycle`) to transition to `FOREGROUND` after a successful command response following an `ACTIVATION_ONLY` prompt
- [x] 3.6 Ensure `ACTIVATION_UNSURE` never triggers a mode transition
- [x] 3.7 Fix `_capture()` empty-audio early return to yield the declared `(VoiceInput, WakeWordResult)` tuple (latent unpack crash) with regression tests

## 4. Verification

- [x] 4.1 Run all unit tests including the new `test_interaction_modes.py`
- [ ] 4.2 Manual E2E test: "Luna, qué hora es?" -> respond -> verify subsequent "qué hora es?" works without "Luna"
- [ ] 4.3 Manual E2E test: "Luna" -> prompt -> "qué hora es?" -> respond -> verify subsequent command works without "Luna"
- [ ] 4.4 Manual E2E test: "descansa" in FOREGROUND -> verify transition to BACKGROUND and confirmation phrase
- [ ] 4.5 Manual E2E test: verify "Luna descansa" also works for exit
- [ ] 4.6 Manual E2E test: verify UNSURE does not enter FOREGROUND
