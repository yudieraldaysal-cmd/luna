## 1. Connection Detection

- [ ] 1.1 Create `src/luna/connectivity.py` with `ConnectionDetector` class
    - [ ] detect() method that returns True/False
    - [ ] configurable probe host and timeout
    - [ ] result cached for session duration
- [ ] 1.2 Add config entries: `CONNECTIVITY_TIMEOUT`, `CONNECTIVITY_PROBE_HOST`
- [ ] 1.3 Add tests: `tests/test_connectivity.py` with mock online/offline

## 2. Backend Selection

- [ ] 2.1 Create `src/luna/domain/model_selector.py` with `LanguageModelBackend` enum and `ModelSelector.select_backend(online, remote_config)` 
    - Returns local LlamaCppModel instance if offline or no remote config
    - Returns RemoteModel instance if online and remote config present
- [ ] 2.2 Integrate `ModelSelector` into `VoiceLoop.__init__` and `_respond`:
    - Call `select_backend` before the existing routing logic
    - Store selected backend instance as `self._model`
- [ ] 2.3 Update `cli/main.py` to pass remote config from env vars

## 3. Remote Model Adapter

- [ ] 3.1 Create `src/luna/llm/remote_model.py` with `RemoteModel` implementing `LanguageModel` Protocol
    - `complete(messages)` sends POST to OpenRouter API
    - Handles `/no_think` soft switch via system message
    - Strips residual `thinking` blocks defensively
    - Returns `Completion(text, finish_reason)`
    - Raises specific exceptions on HTTP errors (401, 500, timeout) for degradation
- [ ] 3.2 Add config entries: `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`
- [ ] 3.3 Add tests: `tests/test_remote_model.py` with mocked HTTP responses

## 4. Verification

- [ ] 4.1 Run full pytest suite; all existing tests pass unchanged when `model=None` and no remote key
- [ ] 4.2 Manual E2E: "Luna" en red con key de OpenRouter → modelo remoto responde
- [ ] 4.3 Manual E2E: "Luna" sin internet ni key → degrade a reglas deterministas instantáneas
- [ ] 4.4 Manual E2E: "Luna" en red sin key → degrade a modelo local Qwen3
- [ ] 4.5 Verificar que wake word "Luna" + BACKGROUND/FOREGROUND modes siguen intactos
