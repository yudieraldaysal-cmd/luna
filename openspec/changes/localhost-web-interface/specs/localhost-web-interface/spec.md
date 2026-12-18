## Purpose

Gives Luna a browser interface served on localhost so the user can talk to her by voice or text from any device on the local network, reusing the existing voice pipeline and personality while keeping offline-first behaviour.

## ADDED Requirements

### Requirement: Core service boundary
The system SHALL expose Luna's interaction logic through a service layer usable by both the CLI voice loop and the web API, so that neither interface contains duplicated routing, action or LLM logic.

#### Scenario: Same behaviour across interfaces
- **WHEN** the same utterance is processed through the CLI and through the web API
- **THEN** the intent classification and reply text are equivalent

#### Scenario: Service usable without audio hardware
- **WHEN** the service is created on a machine with no microphone
- **THEN** text interactions still work and only voice endpoints degrade

### Requirement: Text chat endpoint
The system SHALL expose an HTTP endpoint that accepts text and returns Luna's reply together with intent, backend and conversational mode.

#### Scenario: Greeting by text
- **WHEN** the client posts the text "hola"
- **THEN** the response contains a Spanish greeting, intent `greeting` and the current backend

#### Scenario: Deterministic actions keep priority
- **WHEN** the client posts an utterance that maps to an allowed action
- **THEN** the action executor handles it and the response reports the action intent

### Requirement: Full voice turn endpoint
The system SHALL expose an HTTP endpoint that accepts a WAV recording, transcribes it, routes it like text, and returns both the reply text and a synthesized WAV reply.

#### Scenario: Voice turn round trip
- **WHEN** the client uploads a short Spanish WAV recording
- **THEN** the response contains the transcript, the reply text and a base64 WAV suitable for playback

#### Scenario: Empty audio rejected
- **WHEN** the client uploads an empty payload
- **THEN** the endpoint answers with a 400 error

### Requirement: Speech synthesis endpoint
The system SHALL expose an HTTP endpoint that converts arbitrary text into a WAV file using the local TTS engine.

#### Scenario: Synthesize arbitrary text
- **WHEN** the client posts text to the synthesis endpoint
- **THEN** a `audio/wav` response is returned that a browser can play

### Requirement: Status and mode control
The system SHALL expose endpoints to read the current status (connectivity, backend, mode, conversational flag) and to toggle conversational mode from the web client.

#### Scenario: Status readable
- **WHEN** the client requests status
- **THEN** the response reports online state, backend, interaction mode and conversational flag

#### Scenario: Mode toggled from web
- **WHEN** the client toggles conversational mode
- **THEN** subsequent conversational utterances follow the new mode and status reflects it

### Requirement: Personality editing
The system SHALL expose endpoints to read and update personality traits, persisting updates to the TOML personality file.

#### Scenario: Read traits
- **WHEN** the client requests personality
- **THEN** the current traits from the TOML file are returned

#### Scenario: Persist trait update
- **WHEN** the client updates a trait value
- **THEN** the TOML file is rewritten with the new value and later reads return it

### Requirement: Static frontend delivery
The system SHALL serve the built web client as static files from the same HTTP server so a single command exposes both API and UI.

#### Scenario: Single command serves everything
- **WHEN** the server is started
- **THEN** the UI is reachable at `/` and the API under `/api`

### Requirement: CLI entry points
The CLI SHALL keep the voice loop as the default command and SHALL add a `serve` command that starts the web server with configurable host and port.

#### Scenario: Serve command
- **WHEN** the user runs `luna serve --port 8080`
- **THEN** the web server binds that port and the UI becomes reachable

#### Scenario: Default stays voice
- **WHEN** the user runs `luna` with no arguments
- **THEN** the voice interaction loop starts as before

## ADDED Requirements (v1.1)

### Requirement: Streaming voice WebSocket
The system SHALL expose a WebSocket endpoint that accepts raw PCM audio frames while the user speaks and returns incremental transcripts and a final turn.

#### Scenario: Audio streams in frames
- **WHEN** the client sends Int16LE mono 16 kHz PCM chunks followed by a `stop` control message
- **THEN** the server finalizes the turn and returns transcript, reply text and a WAV reply frame

#### Scenario: Partial transcript
- **WHEN** the client requests a `partial` transcript while audio has been buffered
- **THEN** the server returns the current best-effort transcription without ending the turn

#### Scenario: Event loop stays responsive
- **WHEN** transcription or synthesis is running for one session
- **THEN** other HTTP requests continue to be served

### Requirement: Live voice feedback
The client SHALL show voice session state (listening, transcribing, thinking, speaking) and the live partial transcript, and SHALL render an audio waveform for both capture and playback.

#### Scenario: State visible
- **WHEN** the user holds the microphone button
- **THEN** the UI shows the listening state and updates the partial transcript as it arrives

#### Scenario: Waveform reflects audio
- **WHEN** the microphone is capturing or Luna's reply is playing
- **THEN** the waveform animates with the audio amplitude

### Requirement: Conversation persistence
The client SHALL persist the conversation locally and restore it on reload, and SHALL allow clearing it.

#### Scenario: Reload keeps history
- **WHEN** the page is reloaded
- **THEN** the previous messages are restored from local storage

#### Scenario: Clear resets history
- **WHEN** the user clears the conversation
- **THEN** local storage no longer contains the messages

### Requirement: Theming
The client SHALL support dark, light and automatic themes, persisting the choice.

#### Scenario: Theme cycles
- **WHEN** the user cycles the theme control
- **THEN** the interface switches between dark, light and auto and remembers the choice

### Requirement: Keyboard operation
The client SHALL provide keyboard shortcuts for push-to-talk, input focus and closing dialogs.

#### Scenario: Hold space to talk
- **WHEN** the user holds the space bar outside a text field
- **THEN** recording starts and stops on release

#### Scenario: Focus and dismiss
- **WHEN** the user presses Ctrl/Cmd+K or Escape
- **THEN** the text input receives focus or the open dialog closes

## ADDED Requirements (v1.2)

### Requirement: Text document attachments
The system SHALL accept text document uploads, keep them as conversation context, and expose listing and removal.

#### Scenario: Upload accepted
- **WHEN** the client uploads a supported text file under the size cap
- **THEN** the server returns an identifier, character count and a preview

#### Scenario: Unsupported type rejected
- **WHEN** the client uploads a binary or unsupported extension
- **THEN** the server answers 415 without storing anything

#### Scenario: Context used for replies
- **WHEN** the client sends text referencing attached document ids
- **THEN** the document contents are included as context within the configured budget

#### Scenario: Attachment removed
- **WHEN** the client deletes an attachment
- **THEN** later requests no longer include its content

### Requirement: Wake-word gated continuous listening
The client SHALL offer a continuous listening mode that auto-captures utterances and the server SHALL only process those containing the wake word.

#### Scenario: Utterance without wake word discarded
- **WHEN** the captured audio does not contain the wake word
- **THEN** the server answers `no_wake` with the transcription and does not reply or speak

#### Scenario: Utterance with wake word processed
- **WHEN** the captured audio starts with the wake word
- **THEN** the remainder is routed normally and a spoken reply is returned

### Requirement: Conversation export
The client SHALL allow exporting the conversation as JSON and as Markdown.

#### Scenario: Export downloads a file
- **WHEN** the user chooses an export format
- **THEN** a file with the full conversation is downloaded

### Requirement: Multi-tab synchronisation
The client SHALL keep open tabs in sync when the conversation changes.

#### Scenario: Message appears in other tabs
- **WHEN** a message is appended in one tab
- **THEN** other open tabs update their conversation without a reload
