## Context

`VoiceLoop` currently owns orchestration, audio and routing in one class, and speaks through TTS directly. A browser client cannot reuse that class because it assumes microphone hardware and blocks on playback. The web interface therefore needs a service boundary that both interfaces share. See proposal.md.

## Goals / Non-Goals

**Goals**
- One `LunaService` used by CLI and HTTP.
- Text and full voice turn over HTTP, WAV in and WAV out.
- Personality readable and editable from the UI, persisted to TOML.
- Single process serves API and static UI.
- Offline-first unchanged: rules answer when no model is available.

**Non-Goals (v1.0)**
- No WebSocket audio streaming (v1.1).
- No wake word in the browser (v1.1).
- No authentication beyond localhost binding.
- No chat persistence server-side (client keeps its own state).

## Decisions

### D1: Service extraction
`LunaService.handle_text()` owns the routing pipeline (mode toggle → forbidden check → action parse → router → optional LLM). `VoiceLoop` keeps audio capture, wake word, TTS playback and mode state machine for the CLI. The HTTP layer calls the service only.

### D2: FastAPI + uvicorn
FastAPI provides typed request/response models, automatic OpenAPI docs at `/docs`, and dependency injection for the service. uvicorn is the ASGI runner. Both are local-only and add no cloud dependency.

### D3: WAV in, WAV out
Browsers' `MediaRecorder` emits webm/opus which `soundfile` cannot decode. The client therefore captures raw PCM through an `AudioContext`, downsamples to 16 kHz and encodes a WAV header in JavaScript (`useAudio`). The server decodes with `soundfile`, transcribes with the existing Faster-Whisper adapter, and synthesizes the reply with Kokoro, returning base64 WAV for playback via an `Audio` element. This avoids adding ffmpeg.

### D4: Lazy heavy model loading
Whisper and Kokoro models load on first audio request, not at server startup, so text chat is available immediately and machines without audio models still work.

### D5: Personality persistence
`PATCH /api/personality` merges the patch into the TOML and rewrites it with `tomli-w`; the service rebuilds its `PromptBuilder` in place. Paths resolve through `config.BASE_DIR` so they are independent of the working directory.

### D6: Static delivery and SPA fallback
The built client lives in `web/dist` and is mounted at `/`; a catch-all route returns `index.html` so client-side routes work. In development Vite proxies `/api` to the server on port 8080.

### D7: Streaming protocol (v1.1)
`WS /api/ws/audio` accepts Int16LE mono 16 kHz binary frames and JSON control frames (`start`, `partial`, `stop`). The server accumulates bytes, answers `partial` with a best-effort Whisper pass, and on `stop` runs transcription → routing → synthesis, then sends a `final` JSON frame followed by a binary WAV frame. All blocking model work runs via `asyncio.to_thread` so the ASGI loop keeps serving.

### D8: Client-side capture and visualisation (v1.1)
`useStreamingAudio` captures through `ScriptProcessorNode`, downsamples to 16 kHz, converts to Int16 and pushes 250 ms frames; it requests partials every 1.2 s. Playback decodes the returned WAV into an `AudioBuffer` routed through an `AnalyserNode`, which also drives the `Waveform` component (shared with the microphone analyser). Legacy `POST /api/voice/turn` remains as a fallback path.

### D9: Local persistence and theming (v1.1)
Conversation lives in `localStorage` (`luna.conversation.v1`, capped at 200 messages) and the theme in `luna.theme`, resolved against `prefers-color-scheme` when set to auto. Both are client-only: no server state is added.

### D10: Wake gate on the server (v1.2)
Continuous listening is captured client-side with an energy threshold on 250 ms frames (speech > 0.018 RMS, stop after ~850 ms silence with ≥300 ms of speech). The turn is sent with `wake_gate: true`; the server transcribes once, reuses `WhisperWakeWord.analyze`, and either answers `no_wake` (client resumes listening) or routes the remaining text. This keeps wake-word semantics identical to the CLI without a second transcription pass.

### D11: Document context (v1.2)
Uploads are decoded (UTF-8 with latin-1 fallback), capped at 512 KB and stored in memory keyed by id. `build_context` concatenates selected documents up to 12 000 characters and `handle_text` appends them as a context block. In rules-only mode the deterministic router simply ignores the block.

### D12: Export and tab sync (v1.2)
Exports are generated client-side from the local history (JSON and Markdown) and downloaded as blobs. Tabs synchronise through `BroadcastChannel("luna.conversation")` with localStorage as the durable copy; remote updates are applied without re-broadcasting.

## Risks / Trade-offs

- Audio turn is a single blocking request (~seconds with Whisper + Kokoro). Acceptable for v1.0; streaming WebSocket is planned for v1.1.
- No auth: binding is expected to localhost/LAN only.
- `tomli-w` is required only for writing personality; reading uses stdlib `tomllib`.
