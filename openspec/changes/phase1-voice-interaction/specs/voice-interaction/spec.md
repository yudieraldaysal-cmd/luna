## Purpose

Enables fully spoken, end-to-end interaction with Luna using voice: detecting her wake word, classifying the utterance into activation states, capturing follow-up speech, routing recognized requests to a deterministic response layer, and answering out loud through the speaker. Operates fully offline with no LLM.

## ADDED Requirements

### Requirement: Wake word classification
The system SHALL accept a transcribed audio segment and classify it as exactly one of: `REMOVED` (no wake word), `ACTIVATION_ONLY` (wake word with no command), or `ACTIVATION_WITH_INPUT` (wake word followed by command text). The classification SHALL be robust to minor phonetic variations and SHALL reject non-Latin script wake candidates and mid-sentence occurrences.

#### Scenario: Bare activation
- **WHEN** the transcribed utterance contains only the wake word "luna"
- **THEN** the system classifies the input as `ACTIVATION_ONLY` with no remaining command text

#### Scenario: Chained command
- **WHEN** the transcribed utterance is "Luna, what time is it?"
- **THEN** the system classifies the input as `ACTIVATION_WITH_INPUT` and the remaining command text is "what time is it?"

#### Scenario: Wake word at end of phrase
- **WHEN** the transcribed utterance is "Hello Luna"
- **THEN** the system classifies the input as `ACTIVATION_WITH_INPUT` and the remaining command text is "hello"

#### Scenario: No wake word
- **WHEN** the transcribed utterance contains none of the supported wake-word forms
- **THEN** the system classifies the input as `REMOVED`

#### Scenario: Non-Latin wake candidate rejected
- **WHEN** the transcribed utterance contains the wake word written in a non-Latin script (for example Cyrillic "лу́на")
- **THEN** the system classifies the input as `REMOVED`

#### Scenario: Mid-sentence word rejected
- **WHEN** the transcribed utterance contains the wake word only in the middle of a sentence (for example "the luna is beautiful")
- **THEN** the system classifies the input as `REMOVED`

#### Scenario: Phonetic near-match accepted
- **WHEN** the transcribed utterance is a minor phonetic variation of the wake word (for example "lula" or "lurna")
- **THEN** the system classifies the input as an activation ("Luna" was recognized)

### Requirement: Spoken interaction loop
The system SHALL run a continuous loop that awaits speech, and once activated, either responds directly to a chained command in a single utterance or prompts for and then accepts a follow-up command.

#### Scenario: One-shot command activation
- **WHEN** Luna is waiting and the user says "Luna, what time is it?" as a single utterance
- **THEN** the system responds to "what time is it?" without capturing any additional speech

#### Scenario: Two-step activation
- **WHEN** Luna is waiting and the user says only "Luna"
- **THEN** the system asks a short confirmation prompt (for example "Yes?") and begins listening for a follow-up

#### Scenario: Command after prompt
- **WHEN** Luna has asked her confirmation prompt and the user replies with a command that contains no wake word (for example "what time is it?")
- **THEN** the system responds to that command

#### Scenario: Silence while waiting
- **WHEN** Luna is waiting and no speech is captured
- **THEN** the system remains waiting without interrupting

### Requirement: Deterministic response layer
The system SHALL route recognized command text to a deterministic, rule-based response layer that requires no large language model. The layer SHALL handle at minimum: greeting, current time, current date, echo of recognized input, and a fallback for unrecognized input.

#### Scenario: Greeting
- **WHEN** the command text is a greeting (for example "hello")
- **THEN** the system produces a spoken greeting response

#### Scenario: Current time
- **WHEN** the command text asks for the time (for example "what time is it?")
- **THEN** the system produces a spoken response that includes the current time

#### Scenario: Current date
- **WHEN** the command text asks for the date
- **THEN** the system produces a spoken response that includes the current date

#### Scenario: Echo
- **WHEN** the command text is a recognized test phrase (for example "this is a test")
- **THEN** the system produces a spoken response that acknowledges the recognized phrase

#### Scenario: Unrecognized input
- **WHEN** the command text matches no known intent
- **THEN** the system produces a spoken fallback response that does not claim an understanding it does not have

### Requirement: Spoken output
The system SHALL produce every response as audible speech through the default audio output device, entirely from locally available speech synthesis. No response SHALL require a file to be generated on disk as a precondition.

#### Scenario: Response is spoken aloud
- **WHEN** a response has been produced
- **THEN** the system plays the response through the default speaker output

#### Scenario: Continuous loop after response
- **WHEN** a response has finished playing
- **THEN** the system returns to waiting for the next interaction

### Requirement: English interactions
The system SHALL conduct all interaction speech in English: the confirmation prompt and all response texts SHALL be produced in English.

#### Scenario: English prompt and responses
- **WHEN** Luna is activated and responds
- **THEN** the spoken prompt and responses are in English

### Requirement: Offline operation
The system SHALL run the entire interaction loop without any network access. It SHALL never require downloading models, checking for updates, or contacting remote services during normal operation.

#### Scenario: Fully local interaction
- **WHEN** the system is running the interaction loop with no network connectivity
- **THEN** wake-word detection, speech recognition, response generation, and speech synthesis all continue to function locally