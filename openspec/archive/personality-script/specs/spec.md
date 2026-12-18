
## Purpose

Makes Luna's personality come from a static TOML file that is injected into every LLM system prompt, ensuring consistent tone and style regardless of backend.

## ADDED Requirements

### Requirement: Personality TOML file
The system SHALL load a personality TOML file at VoiceLoop init and SHALL inject its traits into the system prompt for every LLM call.

#### Scenario: TOML loaded at init
- **WHEN** VoiceLoop starts
- **THEN** the personality TOML file is read from `assets/personality/luna_base.toml` and its contents are compiled into a system prompt block

#### Scenario: TOML blocks system prompt
- **WHEN** the system prompt is built for an LLM call
- **THEN** the personality traits (humor, sarcasm, curiosity, amability, seriousness) are included as directives

### Requirement: Trait consistency
The system SHALL use the same personality traits for every LLM call within a session and SHALL NOT change them unless VoiceLoop is restarted.

#### Scenario: Consistent personality
- **WHEN** the user asks multiple questions in the same session
- **THEN** the tone and style remain consistent across all responses

### Requirement: Trait categories
The TOML file SHALL define the following trait categories with sensible defaults:
- `humor`: moderate | low | high
- `sarcasm`: low | moderate | high (restricted to non-serious contexts)
- `curiosity`: moderate | high
- `amability`: moderate | high
- `seriousness`: moderate | low

#### Scenario: Default traits
- **WHEN** no TOML file exists
- **THEN** the system uses sensible defaults: humor=moderate, sarcasm=low, curiosity=moderate, amability=moderate, seriousness=moderate

#### Scenario: Custom traits
- **WHEN** a TOML file exists with custom values
- **THEN** the custom values override the defaults
