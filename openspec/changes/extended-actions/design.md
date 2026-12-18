# Design — extended-actions

## Context

The action pipeline is `is_forbidden()` → `parse_command()` → `Executor.perform()` (`app/voice_loop.py:178-189`), with a closed `ActionId` enum, keyword sets and opener verbs in `domain/actions.py`, and fixed-argv execution plus path/URL re-validation in `tools/executor.py`. Folder resolution already implements canonical-name matching (exact → fuzzy ≤1 → phonetic), depth-based homonym tiebreak, hidden-dir and symlink exclusion over `ALLOWED_FOLDER_ROOTS`. Environment facts verified on this machine: `playerctl` is installed (MPRIS control), `mpv ≥ 0.38` is the system default for audio/video and exposes MPRIS natively, `btop` is installed. See proposal for motivation.

## Goals / Non-Goals

**Goals:**
- Three new action families behind the *existing* permission pipeline; zero changes to the forbidden-word gate or to `voice_loop`.
- Player-agnostic transport control (works for music and video alike) without coupling Luna to a specific player.
- Media-file resolution that inherits every safety property of folder resolution.

**Non-Goals:**
- No reminders (future change; also where scoped forbidden-word rules belong).
- No playlist/volume/shuffle-state management beyond the single shuffle launch.
- No permission-model refactor: blocklist stays global because none of the new phrases collide with it.

## Decisions

### D1: playerctl as the transport mechanism
All four transport actions run the fixed argv `(playerctl, <verb>)` against whatever player is registered via MPRIS — mpv, browsers, anything compliant. Alternative rejected: per-player CLI control would couple Luna's domain to specific applications; MPRIS keeps the executor replaceable at zero cost since `playerctl` is already installed. The status probe uses `playerctl status` exit code/output to decide between inform / resume / launch for `PLAY_MUSIC`, keeping that decision in the executor (permission layer), not the parser.

### D2: Eight explicit ActionIds instead of one parameterized media id
`MEDIA_PAUSE`, `MEDIA_RESUME`, `MEDIA_NEXT`, `MEDIA_PREV`, `PLAY_MUSIC`, `PLAY_MEDIA`, `SYSTEM_ACTIVITY`, `LAUNCH_SYSTEM_MONITOR` extend the existing enum exactly like the six current entries. Alternatives rejected: a generic `MEDIA(command)` id would move verb semantics into params and weaken the whitelist ("the action id must be known" check); a registry refactor of the whole parser is unnecessary churn for this size.

### D3: Per-family opener verbs, short verbs exact-only
Each family owns its trigger verbs: transport (`pausa/pausar/reanuda/reanudar/siguiente/anterior`), playback (`reproduce/reproducir/pon`), activity (`muestra/mostrar/dime`), monitor rides on existing openers + `monitor del sistema`. The existing `_OPENERS` gate becomes family-aware rather than global. Tokens shorter than 4 characters (e.g. "pon") match **exactly only** — the shared fuzzy matcher has `min_length=4` for a reason: STT mis-transcriptions of short words would otherwise fire actions. Alternative rejected: lowering `min_length` globally to admit "pon" into fuzzy matching.

### D4: Media-file index mirrors the folder index
A second index built by the same walk pattern over `ALLOWED_MEDIA_ROOTS = (~/Videos, ~/Music)` maps canonical file names to paths, indexing *files* with media extensions and applying the same guards: no dot-prefixed entries, no symlinks followed or matched, depth tiebreak, ambiguous-homonym refusal, `is_relative_to(root)` verification. Kept separate from the folder index so folder commands never resolve to files. Alternative rejected: reusing XDG user-dirs discovery adds a dependency for no safety gain.

### D5: SYSTEM_ACTIVITY reads /proc directly, returns argv=None
CPU% from two samples of `/proc/stat` (short interval) and RAM% from `/proc/meminfo`, formatted into a Spanish sentence returned as `LaunchResult(feedback=..., argv=None)` — the result type already supports speak-only outcomes, so `voice_loop` stays untouched. Alternatives rejected: spawning `btop`/`htop` for data (violates "no window" spec scenario); adding `psutil` as a dependency (constitution requires justification; stdlib suffices).

### D6: PLAY_MUSIC launches mpv in shuffle mode over the library root
Fixed argv `(mpv, --shuffle, --no-video, <music root>)`; `--no-video` keeps audio files front-and-center even if the library contains video. The music root is the first allowed media root flagged as music in config. If the probe finds an active-but-paused player it resumes via D1 instead of launching a second player.

### D7: LAUNCH_SYSTEM_MONITOR follows the nvim pattern
`(alacritty, -e, btop)` composed from the configured terminal, mirroring `_open_nvim`. Configurable via `MONITOR_LAUNCH` so the terminal or TUI can change without touching code.

## Risks / Trade-offs

- ["disco" remains globally forbidden] → album-style requests ("reproduce el disco de…") are refused by the pre-gate before parsing; accepted until reminders force scoped rules. Parser keywords deliberately avoid "disco".
- [MPRIS absent when some future player lacks it] → `playerctl` reports no player; every transport action degrades to the honest "nothing playing" reply (Constitution XI: honesty over pretending).
- [`playerctl status` wording varies across versions] → the probe relies on exit codes and stable tokens, and is wrapped in the same defensive try/except style as the rest of the executor; failure reads as "no player".
- [Two indexes double home-walk cost] → the media index walks only `~/Videos` + `~/Music` (small trees) with the same TTL cache as folders.
- [Short exact-match verbs still mis-trigger?] → "pon" alone cannot parse (needs playback keywords too); tests cover innocent phrases.

## Migration Plan

Pure additive: new enum members, handlers, config defaults. Old behavior untouched, rollback = revert commit. New system binaries are prerequisites already present on this machine; config defaults degrade gracefully (missing binary → subprocess error surfaces as spoken failure, loop continues).
