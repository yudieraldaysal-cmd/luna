## 1. Config

- [x] 1.1 Extend `src/luna/config.py` with `PLAYERCTL_CMD`, `MUSIC_LAUNCH`, `VIDEO_LAUNCH`, `ALLOWED_MEDIA_ROOTS` (~/Videos, ~/Music), `MEDIA_INDEX_TTL_SECONDS`, `MEDIA_EXTENSIONS`, and `MONITOR_LAUNCH`

## 2. Domain Layer (pure parsing)

- [x] 2.1 Add the eight new `ActionId` members to `src/luna/domain/actions.py`: `MEDIA_PAUSE`, `MEDIA_RESUME`, `MEDIA_NEXT`, `MEDIA_PREV`, `PLAY_MUSIC`, `PLAY_MEDIA`, `SYSTEM_ACTIVITY`, `LAUNCH_SYSTEM_MONITOR`
- [x] 2.2 Add per-family trigger verb sets and keyword sets (transport verbs, playback verbs incl. exact-only "pon", activity verbs, monitor keywords) and make the opener gate family-aware in `parse_command`
- [x] 2.3 Parse named media requests: extract song/video name after playback verbs + media keywords (`canción/video/película/canciones`) into `PLAY_MEDIA(name)` params
- [x] 2.4 Extend `tests/test_actions.py`: one parse case per new action family, forbidden-word interplay ("borra la lista de reproducción" refused), short-token fuzzy safety, innocent phrases that must not parse ("pon" alone, "muestra la carpeta")

## 3. Executor Layer

- [x] 3.1 Build the media-file index in `tools/executor.py`: walk only `ALLOWED_MEDIA_ROOTS`, index files with configured extensions, reuse canonical matching/depth tiebreak/hidden+symlink exclusion/TTL cache; keep separate from the folder index
- [x] 3.2 Implement transport handlers: fixed argv `(playerctl, pause|play|next|previous)` for the four ids; no-player and error paths return honest spoken feedback without launching anything
- [x] 3.3 Implement `PLAY_MUSIC`: probe `playerctl status` → paused player resumes via transport path; already-playing reports back; otherwise speak "nothing playing" feedback plus shuffled launch argv from `MUSIC_LAUNCH` over the music root
- [x] 3.4 Implement `PLAY_MEDIA`: resolve name through the media-file index with ambiguous/not-found refusals; launch `(mpv, <resolved file>)` from `VIDEO_LAUNCH`
- [x] 3.5 Implement `SYSTEM_ACTIVITY`: read `/proc/stat` (two samples) + `/proc/meminfo`, return `LaunchResult(feedback="CPU al X%, RAM al Y%.", argv=None)`; never spawns a process
- [x] 3.6 Implement `LAUNCH_SYSTEM_MONITOR`: compose `(terminal, -e, btop)` per config, mirroring `_open_nvim`

## 4. Executor Tests

- [x] 4.1 Extend `tests/test_executor.py` dry-run argv assertions: each transport id, shuffle launch after no-player probe (probe mocked), resume-instead-of-launch when paused, already-playing informs
- [x] 4.2 Media resolution tests: named video resolves under roots, not-found refusal, homonym ambiguity refusal, symlinked/outside-root names never resolve, hidden files excluded
- [x] 4.3 `SYSTEM_ACTIVITY` returns argv=None with both percentages in feedback and spawns nothing (dry_run); unknown action still refused; traversal attempts on PLAY_MEDIA refused

## 5. Verification

- [x] 5.1 Run full pytest suite; all existing tests pass unchanged
- [ ] 5.2 Manual E2E: "Luna, siguiente canción" / "pausa la música" / "reanuda la música" control an active mpv session
- [ ] 5.3 Manual E2E: "Luna, reproduce música" with nothing open announces and starts shuffled library playback; second call while playing reports instead of relaunching
- [ ] 5.4 Manual E2E: "Luna, reproduce el video <nombre>" opens that file in mpv; invented name gets a spoken not-found
- [ ] 5.5 Manual E2E: "Luna, muestra actividad del sistema" speaks CPU/RAM summary without opening windows; "abre el monitor del sistema" launches btop
