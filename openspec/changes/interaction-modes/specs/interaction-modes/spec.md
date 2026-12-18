## Purpose

Defines two persistent interaction modes for Luna's voice loop: BACKGROUND (wake word required for every interaction) and FOREGROUND (after activation with a command, Luna remains available for subsequent interactions without requiring the wake word again, until the user explicitly says "descansa").

## ADDED Requirements

### Requirement: Interaction mode state

The system SHALL maintain an interaction mode that is either `BACKGROUND` or `FOREGROUND`. The mode SHALL be ephemeral (not persisted across restarts) and SHALL default to `BACKGROUND` on startup.

#### Scenario: Default mode on startup
- **WHEN** Luna starts
- **THEN** the interaction mode is `BACKGROUND`

### Requirement: BACKGROUND mode wake word requirement

In `BACKGROUND` mode, the system SHALL require a wake word to initiate any interaction. Utterances without a wake word SHALL be discarded and not routed to the response layer.

#### Scenario: Background mode discards non-wake utterances
- **WHEN** Luna is in BACKGROUND mode and the user speaks without the wake word
- **THEN** the audio is captured but classified as `REMOVED` and discarded
- **AND** no response is generated

#### Scenario: Background mode activates on wake word with command
- **WHEN** Luna is in BACKGROUND mode and the user says "Luna, qué hora es?"
- **THEN** the system classifies the input as `ACTIVATION_WITH_INPUT`
- **AND** responds to "qué hora es?"
- **AND** transitions to FOREGROUND mode

#### Scenario: Background mode bare activation stays single turn
- **WHEN** Luna is in BACKGROUND mode and the user says only "Luna"
- **THEN** the system classifies the input as `ACTIVATION_ONLY`
- **AND** speaks the foreground confirmation prompt ("claro, te espero")
- **AND** waits for a follow-up command
- **AND** after the follow-up command is processed and responded to, transitions to FOREGROUND mode

#### Scenario: Background mode unsure activation never enters foreground
- **WHEN** Luna is in BACKGROUND mode and the user says something with the wake word but low STT confidence
- **THEN** the system classifies the input as `ACTIVATION_UNSURE`
- **AND** asks the user to repeat
- **AND** remains in BACKGROUND mode regardless of the repeat outcome

### Requirement: FOREGROUND mode wake word optional

In `FOREGROUND` mode, the system SHALL accept and route utterances without requiring a wake word. Any captured utterance SHALL be processed by the response layer (router or action executor).

#### Scenario: Foreground mode accepts command without wake word
- **WHEN** Luna is in FOREGROUND mode and the user says "qué hora es?" (no wake word)
- **THEN** the system routes "qué hora es?" to the response layer
- **AND** generates a spoken response
- **AND** remains in FOREGROUND mode

#### Scenario: Foreground mode still strips wake word if present
- **WHEN** Luna is in FOREGROUND mode and the user says "Luna, abre el navegador"
- **THEN** the system strips the wake word and routes "abre el navegador"
- **AND** executes the action
- **AND** remains in FOREGROUND mode

#### Scenario: Foreground mode unsure activation reprompts and stays foreground
- **WHEN** Luna is in FOREGROUND mode and the user says a command with low STT confidence
- **THEN** the system classifies the input as `ACTIVATION_UNSURE`
- **AND** asks the user to repeat
- **AND** remains in FOREGROUND mode

### Requirement: Exit foreground mode

The system SHALL exit FOREGROUND mode and return to BACKGROUND mode when the user says the exit command. The exit command SHALL be recognized via text normalization and exact matching against a configurable list (default: "descansa"). The wake-word stripping SHALL naturally reduce "luna descansa" to "descansa".

#### Scenario: Exit foreground on "descansa"
- **WHEN** Luna is in FOREGROUND mode and the user says "descansa"
- **THEN** the system speaks "claro, te espero"
- **AND** transitions to BACKGROUND mode

#### Scenario: Exit foreground on "luna descansa"
- **WHEN** Luna is in FOREGROUND mode and the user says "luna descansa"
- **THEN** wake-word stripping reduces it to "descansa"
- **AND** the system speaks "claro, te espero"
- **AND** transitions to BACKGROUND mode

#### Scenario: Exit phrase case and punctuation insensitive
- **WHEN** the user says "DESCANSA" or "descansa." or "Descansa"
- **THEN** the normalized form matches "descansa" and triggers exit

#### Scenario: Exit not triggered in background mode
- **WHEN** Luna is in BACKGROUND mode and the user says "descansa"
- **THEN** the utterance is classified as `REMOVED` (no wake word) and discarded
- **AND** mode remains BACKGROUND

### Requirement: Configurable exit and confirmation phrases

The system SHALL support configuration of the exit command words, the foreground confirmation phrase, and the exit confirmation phrase.

#### Scenario: Default Spanish phrases
- **WHEN** configuration uses defaults
- **THEN** exit word is "descansa"
- **AND** foreground entry confirmation is "claro, te espero"
- **AND** exit confirmation is "de acuerdo, hasta luego"

#### Scenario: Configurable phrases
- **WHEN** configuration overrides the default phrases
- **THEN** the system uses the configured phrases for the respective events