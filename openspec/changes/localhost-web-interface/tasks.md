## 1. Core Service Extraction

- [x] 1.1 Create `src/luna/service.py` with `LunaService`: `handle_text`, `handle_audio_wav`, `get_status`, `toggle_conversational`, `set_conversational`, `synthesize_wav`
- [x] 1.2 Move routing pipeline (mode toggle → forbidden → action → router → LLM) into `LunaService.handle_text`
- [x] 1.3 Keep `VoiceLoop` owning capture/wake word/TTS and delegate conversation to the service layer
- [x] 1.4 Lazy STT/TTS initialisation (`_ensure_stt`, `_ensure_tts`) so text chat works without audio models

## 2. HTTP Server (FastAPI)

- [x] 2.1 Add `fastapi`, `uvicorn[standard]`, `websockets`, `pydantic`, `python-multipart`, `httpx`, `tomli-w` to `pyproject.toml`
- [x] 2.2 Create `src/luna/api/server.py` with lifespan-managed `LunaService`, CORS, `/health`, static mount and SPA fallback
- [x] 2.3 `POST /api/text` → `{text, intent, backend, mode, conversational_mode}`
- [x] 2.4 `GET /api/status` → `{online, backend, mode, conversational_mode, version, uptime}`
- [x] 2.5 `POST /api/mode/toggle` → set or toggle conversational mode
- [x] 2.6 `GET /api/personality` and `PATCH /api/personality` → read/merge traits and persist to TOML
- [x] 2.7 `POST /api/voice/turn` (multipart WAV) → `{transcript, response, intent, backend, audio_base64}`
- [x] 2.8 `POST /api/tts` → `audio/wav` for arbitrary text

## 3. Frontend (React + Vite + TypeScript)

- [x] 3.1 Scaffold `web/` with Vite, React 18, TypeScript, dev proxy to `127.0.0.1:8080`
- [x] 3.2 `services/api.ts` client for every endpoint plus typed models in `types/api.ts`
- [x] 3.3 `hooks/useAudio.ts`: PCM capture, downsample to 16 kHz, WAV encoding, base64 and blob playback
- [x] 3.4 Components: `StatusBar`, `Chat`, `Message`, `MicButton` (push-to-talk), `SettingsModal`
- [x] 3.5 `App.tsx` wiring: status polling, text send, voice turn, mode toggle, personality save, mute
- [x] 3.6 Dark theme CSS (`src/index.css`) with typing indicator and recording glow

## 4. Integration and Config

- [x] 4.1 `cli/main.py` subcommands: `voice` (default) and `serve --host --port --reload`
- [x] 4.2 `config.py`: `WEB_HOST`, `WEB_PORT`
- [x] 4.3 Build pipeline: `npm run build` outputs `web/dist` served by FastAPI

## 5. Verification (v1.0)

- [x] 5.1 Full pytest suite passes (213 tests)
- [x] 5.2 `GET /api/status` returns online/backend/mode
- [x] 5.3 `POST /api/text` returns greeting with intent `greeting`
- [x] 5.4 `POST /api/mode/toggle` flips conversational mode
- [x] 5.5 `PATCH /api/personality` persists to `assets/personality/luna_base.toml`
- [x] 5.6 `POST /api/tts` returns a playable 24 kHz WAV
- [x] 5.7 `POST /api/voice/turn` round trip: WAV → transcript → reply → reply WAV
- [ ] 5.8 Manual browser check: record with mic, hear reply, toggle mode from UI
- [ ] 5.9 Manual check: `luna serve` then open `http://localhost:8080`

## 6. v1.1 — Polished experience

- [x] 6.1 Backend `WS /api/ws/audio`: Int16LE 16 kHz PCM chunks in, `partial`/`final`/`state` events and binary WAV reply out
- [x] 6.2 Offload blocking STT/TTS to threads (`asyncio.to_thread`) so the event loop stays responsive
- [x] 6.3 Frontend `useStreamingAudio`: PCM capture → 250 ms frames → partial requests every 1.2 s → final turn playback
- [x] 6.4 Live partial transcript shown in the voice dock
- [x] 6.5 `Waveform` component driven by an `AnalyserNode` (microphone and reply playback)
- [x] 6.6 Conversation persisted in `localStorage` with a clear button
- [x] 6.7 Themes: dark / light / auto with OS preference listener
- [x] 6.8 Keyboard shortcuts: hold Space to talk, `Ctrl/Cmd+K` focus input, `Esc` close modal
- [x] 6.9 Mute toggle also suppresses streamed replies
- [x] 6.10 Verify streaming round trip (partial + final + WAV) and full pytest suite

## 7. v1.2 — Power features

- [x] 7.1 Text document upload: `POST /api/files` (512 KB cap, text suffixes), `GET /api/files`, `DELETE /api/files/{id}`
- [x] 7.2 Attached documents injected as context for the conversational path (`build_context`, 12k char budget)
- [x] 7.3 Always-listening mode: client-side energy VAD auto-captures utterances and gates them behind the wake word
- [x] 7.4 Wake gate over WebSocket (`stop` with `wake_gate`): server transcribes, checks "luna", answers `no_wake` or `final`
- [x] 7.5 Conversation export to JSON and Markdown from the settings dialog
- [x] 7.6 Multi-tab synchronisation via `BroadcastChannel` + localStorage
- [x] 7.7 Attachment chips in the composer with detach (server-side removal)
- [x] 7.8 Verify: upload/list/delete, text with `file_ids`, wake gate both outcomes, full test suite

## 8. Out of scope (future)

- [ ] 8.1 Image analysis (requires a vision-capable backend)
- [ ] 8.2 Server-side conversation persistence
- [ ] 8.3 Plugin system for custom actions
