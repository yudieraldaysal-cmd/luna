## Purpose

Lets Luna select locally or remotely executed language model based on Internet connectivity, while preserving wake word, BACKGROUND/FOREGROUND modes, and graceful degradation.

## ADDED Requirements

### Requirement: Connectivity detection
The system SHALL detect Internet connectivity through a lightweight probe and SHALL remember the result for the duration of the session.

#### Scenario: Online probe succeeds
- **WHEN** the connectivity probe succeeds
- **THEN** the system marks the session as online and uses the remote backend

#### Scenario: Online probe fails
- **WHEN** the connectivity probe fails
- **THEN** the system marks the session as offline and uses the local backend

### Requirement: Backend selection based on connectivity
The system SHALL select the language model backend (LOCAL or REMOTE) based on the connectivity state determined at session start.

#### Scenario: Remote backend used when online
- **WHEN** the session is online and a remote model configuration is present
- **THEN** GREETING and FALLBACK utterances are sent to the remote model

#### Scenario: Local backend used when offline
- **WHEN** the session is offline or no remote configuration exists
- **THEN** GREETING and FALLBACK utterances are processed by the local model or rule-based responses

### Requirement: Graceful degradation
The system SHALL fall back to the local model when the remote backend is unavailable (missing key, network error) and SHALL fall back to rule-based responses when the local model is unavailable.

#### Scenario: Remote unavailable, local used
- **WHEN** the remote backend fails to initialize
- **THEN** the system uses the local model and logs the degradation

#### Scenario: Local unavailable, rules used
- **WHEN** the local model fails to initialize
- **THEN** the system uses deterministic rule-based responses and logs the degradation

### Requirement: Wake word preservation
The system SHALL continue recognizing the wake word "Luna" and SHALL NOT enter conversational mode without the wake word, regardless of selected backend.

#### Scenario: Wake word works with remote backend
- **WHEN** the wake word "Luna" is detected and the remote backend is active
- **THEN** the system processes the subsequent utterance through the remote model

#### Scenario: Wake word works with local backend
- **WHEN** the wake word "Luna" is detected and only the local backend is available
- **THEN** the system processes the subsequent utterance through the local model or rules

### Requirement: Configurable connectivity probe
The system SHALL allow configuration of the probe host, timeout, and retry count so the connectivity check adapts to different network environments.

#### Scenario: Custom probe host
- **WHEN** the configuration specifies a custom probe host
- **THEN** the connectivity check uses the configured host instead of the default

## MODIFIED Requirements (from local-llm-conversation)

### Requirement: Conversational routing
The system SHALL answer greeting and fallback-classified utterances through the selected language model backend, and SHALL continue answering time, date and echo utterances and action commands through the existing deterministic paths.

#### Scenario: Remote routing active
- **WHEN** the selected backend is REMOTE
- **THEN** the spoken reply comes from remote model generation

#### Scenario: Local routing active
- **WHEN** the selected backend is LOCAL
- **THEN** the spoken reply comes from local model generation or rule-based responses

### Requirement: Reasoning suppression
The system SHALL suppress model reasoning traces so that no internal deliberation text is ever synthesized as speech, regardless of backend.

#### Scenario: Clean spoken reply from remote
- **WHEN** the remote model produces a completion containing reasoning-trace markup
- **THEN** the trace is removed before the reply is returned, and only the visible answer text is spoken

### Requirement: Bounded generation
The system SHALL bound every model response by a configured maximum token count and SHALL instruct the model to answer briefly in Spanish, regardless of backend.

#### Scenario: Short conversational answer from remote
- **WHEN** the user asks an open question such as "cuéntame algo interesante"
- **THEN** the generated reply is a short Spanish utterance suitable for speech synthesis

### Requirement: Session conversation history
The system SHALL include the most recent exchanges of the current session as context for conversational replies, bounded to a configured number of turns, and SHALL NOT persist them beyond process lifetime, regardless of backend.

#### Scenario: Follow-up keeps context with remote
- **WHEN** the user asks two related conversational questions in the same session
- **THEN** the second reply reflects the context of the first exchange

#### Scenario: History resets on restart with local
- **WHEN** the voice loop process restarts
- **THEN** previous conversational exchanges are no longer part of any prompt

### Requirement: Model isolation behind a domain port
The application layer SHALL consume local or remote inference only through a domain-level language-model port carrying no vendor-specific types, so the inference backend remains replaceable.

#### Scenario: Backend swap leaves orchestration unchanged
- **WHEN** a different local or remote implementation implements the same domain port
- **THEN** the interaction loop composes and routes identically without code changes outside the adapter
