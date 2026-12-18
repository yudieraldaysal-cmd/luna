## Purpose

Lets Luna hold real conversations through a locally executed language model for greeting and fallback utterances, while keeping deterministic intents, actions and offline resilience intact.

## ADDED Requirements

### Requirement: Conversational routing
The system SHALL answer greeting and fallback-classified utterances through the language model, and SHALL continue answering time, date and echo utterances and action commands through the existing deterministic paths.

#### Scenario: Greeting reaches the model
- **WHEN** the transcript is classified as GREETING
- **THEN** the spoken reply comes from language-model generation, not from the fixed rule text

#### Scenario: Fallback reaches the model
- **WHEN** the transcript matches no rule and no action
- **THEN** the spoken reply comes from language-model generation

#### Scenario: Deterministic intents stay instant
- **WHEN** the transcript asks for the time or date
- **THEN** the reply is produced by the rule layer without any model inference

### Requirement: Reasoning suppression
The system SHALL suppress model reasoning traces so that no internal deliberation text is ever synthesized as speech.

#### Scenario: Clean spoken reply
- **WHEN** the model produces a completion containing reasoning-trace markup
- **THEN** the trace is removed before the reply is returned, and only the visible answer text is spoken

### Requirement: Bounded generation
The system SHALL bound every model response by a configured maximum token count and SHALL instruct the model to answer briefly in Spanish.

#### Scenario: Short conversational answer
- **WHEN** the user asks an open question such as "cuéntame algo interesante"
- **THEN** the generated reply is a short Spanish utterance suitable for speech synthesis

### Requirement: Session conversation history
The system SHALL include the most recent exchanges of the current session as context for conversational replies, bounded to a configured number of turns, and SHALL NOT persist them beyond process lifetime.

#### Scenario: Follow-up keeps context
- **WHEN** the user asks two related conversational questions in the same session
- **THEN** the second reply reflects the context of the first exchange

#### Scenario: History resets on restart
- **WHEN** the voice loop process restarts
- **THEN** previous conversational exchanges are no longer part of any prompt

### Requirement: Graceful degradation
The system SHALL fall back to the existing rule-based response whenever the model cannot be loaded or generation fails, keeping the interaction loop alive.

#### Scenario: Unloadable model degrades safely
- **WHEN** the model file is missing or fails to load
- **THEN** greeting and fallback utterances receive the current rule-based responses and the loop continues running

### Requirement: Model isolation behind a domain port
The application layer SHALL consume local inference only through a domain-level language-model port carrying no vendor-specific types, so the inference backend remains replaceable.

#### Scenario: Backend swap leaves orchestration unchanged
- **WHEN** a different local inference backend implements the same domain port
- **THEN** the interaction loop composes and routes identically without code changes outside the adapter

### Requirement: Conversational mode toggle
The system SHALL provide a voice-command toggle to enable and disable LLM-backed conversational replies. The mode SHALL be OFF by default at startup.

#### Scenario: Default mode is rules-only
- **WHEN** Luna starts and no toggle command has been issued
- **THEN** GREETING and FALLBACK utterances receive rule-based responses, not model generation

#### Scenario: Enable via voice command
- **WHEN** the user says "Luna, modo charla"
- **THEN** the mode becomes active and Luna confirms with a spoken phrase; subsequent GREETING/FALLBACK utterances use the model

#### Scenario: Disable via voice command
- **WHEN** the user says "Luna, modo normal"
- **THEN** the mode becomes inactive and Luna confirms with a spoken phrase; GREETING/FALLBACK revert to rule-based responses

#### Scenario: Toggle persists for session
- **WHEN** the mode is toggled during a session
- **THEN** the state remains until explicitly toggled again or process restart
