## Purpose

Enables fully spoken, end-to-end interaction with Luna using voice: detecting her wake word, classifying the utterance into activation states, capturing follow-up speech, routing recognized requests to a deterministic response layer, and answering out loud through the speaker. Operates fully offline with no LLM.

## ADDED Requirements

### Requirement: Wake word classification
The system SHALL accept a transcribed audio segment and classify it as exactly one of: `REMOVED` (no wake word), `ACTIVATION_ONLY` (wake word with no command), `ACTIVATION_WITH_INPUT` (wake word followed by command text), or `ACTIVATION_UNSURE` (wake word followed by command text whose STT confidence is too low to act on). The classification SHALL be robust to minor phonetic variations, to punctuation around the wake word, and to a Cyrillic rendering of the wake word (Whisper may transcribe the spoken "Luna" as "лу́на"). The classification SHALL detect the wake word at any position within the utterance, because Luna runs in the background and must know when she is invoked even in the middle of a phrase. The classification SHALL reject scripts that cannot render the wake word (for example CJK). When a command is routed, the command text SHALL be everything that follows the wake word; text before it is treated as ambient speech. Bare activation (wake word alone) SHALL NOT depend on STT confidence, since it only triggers a short prompt; routing a command SHALL depend on STT confidence, and a doubtful command SHALL NOT be executed but SHALL prompt the user to repeat it aloud.

#### Scenario: Bare activation
- **WHEN** the transcribed utterance contains only the wake word "luna"
- **THEN** the system classifies the input as `ACTIVATION_ONLY` with no remaining command text

#### Scenario: Bare activation with low STT confidence
- **WHEN** the transcribed utterance contains only the wake word and the STT confidence is low
- **THEN** the system still classifies the input as `ACTIVATION_ONLY`

#### Scenario: Chained command
- **WHEN** the transcribed utterance is "Luna, what time is it?"
- **THEN** the system classifies the input as `ACTIVATION_WITH_INPUT` and the remaining command text is "what time is it?"

#### Scenario: Wake word at end of phrase
- **WHEN** the transcribed utterance is "Hello Luna"
- **THEN** the system classifies the input as `ACTIVATION_ONLY`, because no command follows the wake word

#### Scenario: Wake word with punctuation
- **WHEN** the transcribed utterance is "Luna!" or "LUNA."
- **THEN** the system classifies the input as `ACTIVATION_ONLY`

#### Scenario: Cyrillic rendering activates
- **WHEN** the transcribed utterance is the wake word written in Cyrillic (for example "лу́на" or "Луна")
- **THEN** the system classifies the input as `ACTIVATION_ONLY` or `ACTIVATION_WITH_INPUT` respectively

#### Scenario: Non-transliterable script rejected
- **WHEN** the transcribed utterance is in a script that cannot render the wake word (for example CJK "こんにちは")
- **THEN** the system classifies the input as `REMOVED`

#### Scenario: No wake word
- **WHEN** the transcribed utterance contains none of the supported wake-word forms
- **THEN** the system classifies the input as `REMOVED`

#### Scenario: Wake word anywhere in phrase
- **WHEN** the transcribed utterance is "Arawi, look, come on, Arawi, Luna, why time is it?" with the wake word in the middle
- **THEN** the system classifies the input as `ACTIVATION_WITH_INPUT` and the remaining command text is "why time is it" (everything that follows the wake word)
- **AND** text before the wake word is ignored as ambient speech

#### Scenario: Mid-sentence bare mention
- **WHEN** the transcribed utterance mentions the wake word mid-sentence with nothing after it (for example "just thinking of luna")
- **THEN** the system classifies the input as `ACTIVATION_ONLY` (any mention invokes Luna, as expected for a background voice assistant)

#### Scenario: Phonetic near-match accepted
- **WHEN** the transcribed utterance is a minor phonetic variation of the wake word (for example "lula" or "lurna")
- **THEN** the system classifies the input as an activation ("Luna" was recognized)

#### Scenario: Command with low STT confidence prompts repeat
- **WHEN** the transcribed utterance carries a command and the STT confidence is low
- **THEN** the system classifies the input as `ACTIVATION_UNSURE` and responds with a spoken request to repeat the command, instead of acting on the doubtful command and instead of staying silent
- **AND** the follow-up utterance is then recognized (the state machine is listening after the prompt) so a repeated command without the wake word is still heard

#### Scenario: Unclear-command reprompt is varied
- **WHEN** Luna needs to ask the user to repeat a low-confidence command (or to prompt after a bare activation)
- **THEN** the spoken phrase is drawn from a set of variants (for example "No te escuché bien, ¿puedes repetirlo?" or "¿Dime?") instead of always repeating the same sentence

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

### Requirement: Action execution (launch commands)
The system SHALL execute a small set of Level 1 (reversible, low-risk) launch actions: opening the default browser, opening a known web app (for example YouTube/WhatsApp) through the system web-app launcher, opening Neovim in a terminal (optionally in a named folder), opening a terminal at a folder, and opening the GUI file manager — the last one only when explicitly requested. Action execution SHALL be confined to fixed, validated command templates invoked without a shell; arbitrary free-form commands SHALL never be executed. The system SHALL refuse imperatively ALL destructive or administrative operations (delete, erase, shutdown, reboot, suspend, sudo, install, uninstall, format, partition): such requests SHALL only ever produce a spoken refusal. With the exception of launching the GUI file manager when explicitly requested, command work SHALL happen through the terminal.

#### Scenario: Open default browser
- **WHEN** the command text asks to open the browser (for example "abre el navegador")
- **THEN** the system launches the default browser and speaks a confirmation

#### Scenario: Open a web app
- **WHEN** the command text asks to open a known web app (for example "abre youtube" or "abre whatsapp")
- **THEN** the system launches it as a web app through the system launcher with a fixed, whitelisted URL and speaks a confirmation

#### Scenario: Open Neovim
- **WHEN** the command text asks to open Neovim (for example "abre neovim" or "abre neovim en proyecto-luna")
- **THEN** the system opens a terminal running Neovim (at the named folder when given, otherwise at the home directory) and speaks a confirmation

#### Scenario: Open a folder in the terminal
- **WHEN** the command text asks to open a folder or project (for example "abre la carpeta proyecto-luna")
- **THEN** the system opens a terminal at that folder (resolved under the allowed roots) and speaks a confirmation

#### Scenario: Open the file manager only when explicitly requested
- **WHEN** the command text explicitly asks for the file interface (for example "abre el explorador de archivos")
- **THEN** the system opens the GUI file manager and speaks a confirmation; the file manager SHALL NOT be opened for plain folder requests

#### Scenario: Destructive or administrative command refused
- **WHEN** the command text asks for a destructive or administrative operation (for example "borra mis archivos", "apaga el sistema", "instala docker")
- **THEN** the system SHALL only speak a refusal and SHALL NOT execute anything

#### Scenario: Unknown command refused
- **WHEN** the command text matches no allowed action or chat intent
- **THEN** the system speaks a fallback response without executing anything

#### Scenario: Invalid folder refused
- **WHEN** the named folder does not exist anywhere under the home directory
- **THEN** the system speaks a refusal ("No encontré la carpeta …") and SHALL NOT launch anything

#### Scenario: Phonetic tolerance for action keywords
- **WHEN** the command text contains a keyword slightly mis-transcribed by STT (for example "abre el esplorador de archibos", "abre yutube", "abre el navagador")
- **THEN** the system still recognizes the intended action by exact, fuzzy (≤1 edit), or phonetic matching, and executes it with the canonical parameters (for example the YouTube URL)
- **AND** the trigger verb itself is matched only against an explicit set of variants (no fuzzy matching), so that an innocent phrase such as "sobre el navegador" never triggers an action

### Requirement: Home-wide folder access
The system SHALL resolve named folders for the folder/terminal/Neovim/file-manager actions anywhere under the user's home directory, not just inside a fixed projects root. Any path that starts with a dot (for example `.cache`) SHALL be excluded from resolution, and the resolver SHALL NOT descend into such paths. A folder SHALL resolve when exactly one directory matches its canonical name (lowercase, accent-free, punctuation-free) at the shallowest matching depth; when multiple directories share that shallowest depth the system SHALL produce a spoken ambiguity refusal without launching anything, and when nothing matches it SHALL produce a spoken not-found refusal. Depth preference lets a real `~/Work` beat an identical name buried deep under tool directories, while the same-name-you-want destination stays reachable. The resolution index SHALL be refreshed at most every 60 seconds so newly created folders become reachable without a restart.

#### Scenario: Folder anywhere under home
- **WHEN** the command text asks to open a folder that exists somewhere under the home directory (for example "abre la carpeta work" with `~/Work` present)
- **THEN** the system opens a terminal at that folder and speaks a confirmation

#### Scenario: Folder resolved despite fuzzy or phonetic name variation
- **WHEN** the spoken folder name differs slightly from the on-disk name (for example "abre la carpeta música" when the folder is `Music`)
- **THEN** the system resolves the folder by exact, fuzzy (≤1 edit), or phonetic matching of the canonical name with a minimum-length guard, and opens it

#### Scenario: Nested folder anywhere under home
- **WHEN** the command text asks to open a nested folder (for example "abre la carpeta tries" with `~/Work/tries` present)
- **THEN** the system resolves the folder at any depth under home and opens a terminal there

#### Scenario: Hidden or dot-prefixed folder excluded
- **WHEN** the command text asks to open a folder whose name starts with a dot, or a folder that only exists inside a dot-prefixed path (for example `.config`)
- **THEN** the system never resolves it and SHALL NOT descend into hidden directories while searching

#### Scenario: Homonym at shallowest depth wins
- **WHEN** two or more directories under home share a canonical name but one sits closer to home (for example `~/Work` versus an identical `work` buried in `android-sdk/...`)
- **THEN** the system resolves the shallowest one (the real `~/Work`)

#### Scenario: Ambiguous folder refused
- **WHEN** two or more directories under home share the same canonical name at the same minimal depth
- **THEN** the system speaks an ambiguity refusal and SHALL NOT launch anything

### Requirement: Spoken output
The system SHALL produce every response as audible speech through the default audio output device, entirely from locally available speech synthesis. No response SHALL require a file to be generated on disk as a precondition.

#### Scenario: Response is spoken aloud
- **WHEN** a response has been produced
- **THEN** the system plays the response through the default speaker output

#### Scenario: Continuous loop after response
- **WHEN** a response has finished playing
- **THEN** the system returns to waiting for the next interaction

### Requirement: Interaction language
The system SHALL conduct all interaction speech in the configured language, which is Spanish by default: the confirmation prompt and all response texts SHALL be produced in that language. Speech recognition and speech synthesis SHALL be configured for the same language so that spoken commands are routed correctly.

#### Scenario: Spanish prompt and responses
- **WHEN** Luna is activated and responds
- **THEN** the spoken prompt ("¿Dime?") and responses are in Spanish

#### Scenario: Spanish greeting
- **WHEN** the command text is a Spanish greeting (for example "hola")
- **THEN** the system produces a spoken greeting response in Spanish

### Requirement: Offline operation
The system SHALL run the entire interaction loop without any network access. It SHALL never require downloading models, checking for updates, or contacting remote services during normal operation.

#### Scenario: Fully local interaction
- **WHEN** the system is running the interaction loop with no network connectivity
- **THEN** wake-word detection, speech recognition, response generation, and speech synthesis all continue to function locally