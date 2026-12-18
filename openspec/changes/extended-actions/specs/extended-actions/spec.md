# extended-actions — Delta Spec

## Purpose

Extends Luna's whitelisted voice actions with media playback control (any active local player), shuffled or named playback of the local music/video library, and read-only system activity reporting, all executed through the same permission-gated action pipeline.

## ADDED Requirements

### Requirement: Media transport control
The system SHALL map spoken pause, resume, next and previous requests to the corresponding transport command sent to whichever media player is currently registered with the system's media-control interface.

#### Scenario: Next track
- **WHEN** the user says "siguiente canción" while a player is active
- **THEN** the active player advances to the next track and Luna confirms the action

#### Scenario: Previous track
- **WHEN** the user says "anterior canción" while a player is active
- **THEN** the active player returns to the previous track and Luna confirms the action

#### Scenario: Pause
- **WHEN** the user says "pausa la música" while a player is playing
- **THEN** the active player pauses playback and Luna confirms the action

#### Scenario: Resume
- **WHEN** the user says "reanuda la música" while a paused player exists
- **THEN** that player resumes playback and Luna confirms the action

#### Scenario: No active player
- **WHEN** the user issues any transport command and no media player is registered
- **THEN** no process is launched and Luna states there is nothing playing

### Requirement: Transport commands apply to any player kind
Transport commands SHALL control whichever player is currently registered (audio or video alike) without distinguishing between them in the spoken interface.

#### Scenario: Video playback is controlled like music
- **WHEN** a local video is playing and the user says "pausa el video"
- **THEN** the same transport mechanism pauses it

### Requirement: Shuffled music launch
When asked to play music, the system SHALL check whether any media player is currently active: if one is paused the system SHALL resume it; if none exists the system SHALL announce that nothing was playing and then start shuffled playback of the configured local music library.

#### Scenario: Nothing playing starts shuffle
- **WHEN** the user says "reproduce música" and no media player is registered
- **THEN** Luna first announces nothing was playing
- **AND** shuffled playback of the local music library starts

#### Scenario: Paused player resumes instead of relaunching
- **WHEN** the user says "reproduce música" while a player holds paused media
- **THEN** that player resumes and no second player is launched

#### Scenario: Already playing is reported
- **WHEN** the user says "reproduce música" while a player is already playing
- **THEN** Luna reports that music is already playing and launches nothing

### Requirement: Named local media playback
The system SHALL resolve a spoken song or video name against an index of media files located under the allowed media roots only, and launch playback of exactly the resolved file.

#### Scenario: Named video plays from its folder
- **WHEN** the user says "reproduce el video <nombre>" and exactly one file under the allowed media roots matches the name
- **THEN** that file opens in the local media player

#### Scenario: Unknown name is refused safely
- **WHEN** no file matches the requested name
- **THEN** Luna says the item was not found and launches nothing

#### Scenario: Ambiguous homonyms are refused
- **WHEN** two or more files share the best-matching canonical name at equal depth
- **THEN** Luna reports the ambiguity and launches nothing

#### Scenario: Resolution never leaves allowed roots
- **WHEN** a requested name would only match through a symlinked path or outside the allowed media roots
- **THEN** the request resolves as not found and nothing plays

### Requirement: Spoken system activity report
The system SHALL answer spoken system-activity requests with a brief spoken summary of current CPU and memory usage obtained from the operating system's own reporting interfaces, without launching any process or window.

#### Scenario: Activity summary is spoken
- **WHEN** the user says "muestra actividad del sistema"
- **THEN** Luna speaks a short summary including current CPU usage percentage and memory usage percentage

#### Scenario: Report spawns no processes
- **WHEN** the activity summary is produced
- **THEN** no application window or terminal is opened

### Requirement: System monitor launch
The system SHALL open the configured terminal system-monitor tool when explicitly asked for the system monitor.

#### Scenario: Monitor opens in terminal
- **WHEN** the user says "abre el monitor del sistema"
- **THEN** the terminal system monitor opens in a new terminal window

### Requirement: New verbs respect the forbidden-word gate
All new action phrases SHALL pass through the existing destructive/administration word blocklist before parsing, unchanged; phrases combining new verbs with forbidden words MUST be refused.

#### Scenario: Forbidden combination is refused
- **WHEN** the user says something mixing a new verb with a forbidden word such as "borra la lista de reproducción"
- **THEN** the utterance is refused by the existing gate and no action parses

#### Scenario: Short verbs match exactly only
- **WHEN** a transcript contains a short verb-like token of fewer than four letters near but not exactly on a trigger verb
- **THEN** fuzzy matching does not promote it to an action trigger

### Requirement: Fixed argv execution
Every new action SHALL execute through fixed argument vectors with no shell interpretation, and media-file resolution SHALL remain confined to the configured allowed media roots.

#### Scenario: Commands run without a shell
- **WHEN** any extended action executes
- **THEN** the spawned process receives a fixed argv list and no shell is involved
