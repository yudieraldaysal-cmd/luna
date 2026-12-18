## 1. Personality TOML file

- [ ] 1.1 Create `assets/personality/luna_base.toml` with traits and optional sample lines
    - [ ] humor: moderate | low | high
    - [ ] sarcasm: low | moderate | high
    - [ ] curiosity: moderate | high
    - [ ] amability: moderate | high
    - [ ] seriousness: moderate | low
    - [ ] optional: sample opening lines

## 2. PromptBuilder personality injection

- [ ] 2.1 Extend `src/luna/domain/prompt.py` `PromptBuilder.build()` to accept optional personality data
- [ ] 2.2 Add the personality block compilation logic (humor, sarcasm, curiosity, amability, seriousness)
- [ ] 2.3 Ensure the personality block is appended before the user turn in every system prompt
- [ ] 2.4 Ensure fallback to defaults when no TOML file exists

## 3. VoiceLoop integration

- [ ] 3.1 Load personality TOML at VoiceLoop init and pass to PromptBuilder
- [ ] 3.2 Ensure personality is loaded once and cached for the session
- [ ] 3.3 Ensure errors reading the TOML file fall back to defaults without crashing

## 4. Verification

- [ ] 4.1 Manual check: edit `assets/personality/luna_base.toml` and verify Luna's tone changes after restart
- [ ] 4.2 Verify that without the TOML file, Luna uses default personality (no crashes)
- [ ] 4.3 Verify that the change does not affect the offline/remote LLM selection or the wake word logic
