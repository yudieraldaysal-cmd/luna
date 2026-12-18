# Change: Extended Actions (media & system)

## Why

Luna's action layer currently ends at six launch-style commands (browser, web apps, nvim, terminal, folders, file manager). Everyday requests such as "siguiente canción", "reproduce el video X", "muestra actividad del sistema" fall through to conversational fallback because no action exists for them. Project context §9 classifies these as Level 0–1 actions (informational / reversible low-risk), so they belong behind the same whitelist-plus-executor permission gate without touching Luna's safety model.

## What Changes

- Add eight whitelisted `ActionId`s organized in three families:
  - **Media control** (music *and* video players alike, via MPRIS): `MEDIA_PAUSE`, `MEDIA_RESUME`, `MEDIA_NEXT`, `MEDIA_PREV`.
  - **Local media playback**: `PLAY_MUSIC` (shuffled playback of the music library after announcing nothing was playing), `PLAY_MEDIA` (a specific song/video resolved by name under allowed media roots).
  - **System**: `SYSTEM_ACTIVITY` (spoken CPU/RAM summary, spawns nothing), `LAUNCH_SYSTEM_MONITOR` (opens btop in the terminal).
- Extend the parser with per-family opener verbs (`pausa/reanuda/siguiente/anterior`, `reproduce/pon`, `muestra`) alongside the existing open/launch family; short verbs match exactly only (STT fuzzy-safety).
- Executor gains a media-file index (files, not directories) over `ALLOWED_MEDIA_ROOTS`, reusing the existing canonical-name matching, depth tiebreak and hidden/symlink exclusion guards.
- `PLAY_MUSIC` probes `playerctl status` first: an active player is informed about (paused player resumes), otherwise Luna announces there was nothing playing and launches shuffled local playback.
- `SYSTEM_ACTIVITY` returns a speak-only result (`argv=None`, already supported by `LaunchResult`) built from `/proc/stat` and `/proc/meminfo`; no new Python dependency.
- Config additions: `PLAYERCTL_CMD`, `MUSIC_LAUNCH`, `VIDEO_LAUNCH`, `ALLOWED_MEDIA_ROOTS`, `MONITOR_LAUNCH`.
- Explicit non-goals: reminders (future change, including scoped forbidden-word rules), playlist management, volume control, streaming services.

## Capabilities

### New Capabilities
- `extended-actions`: Voice-controlled media playback (control of any active player plus shuffled or named local playback) and read-only system activity reporting, executed through the existing whitelisted-action permission pipeline.

### Modified Capabilities
- None. The existing voice-interaction rule "unmatched text falls back to chat" keeps its meaning; text that previously fell through simply starts matching a new whitelisted action. `FORBIDDEN_WORDS` behavior is unchanged.

## Impact

- **Code**: `src/luna/domain/actions.py` (new ids, verbs, keyword sets), `src/luna/tools/executor.py` (new handlers, media-file index, status probe, /proc reader), `src/luna/config.py` (new tunables). `app/voice_loop.py` needs no changes — it already speaks `result.feedback` for every action result.
- **Dependencies**: none added to the project. `playerctl`, `mpv` and `btop` are pre-existing system binaries invoked as fixed argv lists (documented as environment prerequisites, consistent with alacritty/xdg-open usage).
- **Safety surface**: all new paths go through fixed argv (never shell), file resolution stays inside allowed roots with symlink/traversal rejection; `FORBIDDEN_WORDS` still runs first and blocks none of the new phrases.
- **Testing**: `tests/test_actions.py` (per-family parsing, forbidden-word interplay, exact-only short verbs), `tests/test_executor.py` (dry-run argv assertions, media-file resolution, traversal/symlink refusals, speak-only result, no-player path).
