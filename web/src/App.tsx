import { useCallback, useEffect, useRef, useState } from "react";

import { Chat } from "./components/Chat";
import { MicButton } from "./components/MicButton";
import { SettingsModal } from "./components/SettingsModal";
import { StatusBar } from "./components/StatusBar";
import { Waveform } from "./components/Waveform";
import { useAudio } from "./hooks/useAudio";
import { useConversationStorage } from "./hooks/useConversationStorage";
import { useStreamingAudio, type FinalTurn } from "./hooks/useStreamingAudio";
import { useTheme } from "./hooks/useTheme";
import { api } from "./services/api";
import type { ChatMessage, PersonalityTraits, StatusResponse } from "./types/api";

let counter = 0;
const nextId = () => `${Date.now()}-${counter++}`;

const STATE_LABEL: Record<string, string> = {
  idle: "Lista",
  listening: "Escuchando…",
  transcribing: "Transcribiendo…",
  thinking: "Pensando…",
  speaking: "Hablando…",
};

export default function App() {
  const { messages, setMessages, clear, exportJson, exportMarkdown } = useConversationStorage();
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [traits, setTraits] = useState<PersonalityTraits | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [thinking, setThinking] = useState(false);
  const [input, setInput] = useState("");
  const [muted, setMuted] = useState(false);
  const [liveTranscript, setLiveTranscript] = useState("");
  const [attached, setAttached] = useState<Array<{ id: string; name: string; chars: number }>>([]);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const { theme, cycle: cycleTheme } = useTheme();
  const audio = useAudio();
  const mutedRef = useRef(muted);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const append = useCallback(
    (message: Omit<ChatMessage, "id" | "timestamp">) => {
      setMessages((prev: ChatMessage[]) => [
        ...prev,
        { ...message, id: nextId(), timestamp: Date.now() },
      ]);
    },
    [setMessages],
  );

  const handleFinal = useCallback(
    (turn: FinalTurn) => {
      setThinking(false);
      setLiveTranscript("");
      setStatus((prev) =>
        prev ? { ...prev, conversational_mode: turn.conversationalMode } : prev,
      );
      setMessages((prev: ChatMessage[]) => {
        const cleaned = prev.filter((m) => m.text !== "Escuchando…");
        return [
          ...cleaned,
          {
            id: nextId(),
            role: "user" as const,
            text: turn.transcript || "(audio)",
            timestamp: Date.now(),
          },
          {
            id: nextId(),
            role: "luna" as const,
            text: turn.response,
            intent: turn.intent,
            timestamp: Date.now(),
          },
        ];
      });
    },
    [setMessages],
  );

  const streaming = useStreamingAudio(handleFinal, setLiveTranscript, () => !mutedRef.current);

  useEffect(() => {
    mutedRef.current = muted;
  }, [muted]);

  // A page reload must not silently forget a mode enabled from another client.
  const initialVoiceModeApplied = useRef(false);
  useEffect(() => {
    if (!status || initialVoiceModeApplied.current) return;
    initialVoiceModeApplied.current = true;
    if (status.voice_mode && !streaming.alwaysListening) {
      streaming.setAlwaysListening(true);
      void streaming.start();
    }
  }, [status, streaming]);

  // Keep the status chip in sync with the mode the hook actually enforces.
  useEffect(() => {
    setStatus((prev) =>
      prev && prev.voice_mode !== streaming.alwaysListening
        ? { ...prev, voice_mode: streaming.alwaysListening }
        : prev,
    );
  }, [streaming.alwaysListening]);

  // A turn finished (or was ignored): never leave the UI stuck in "thinking".
  useEffect(() => {
    if (streaming.state === "idle" || streaming.state === "listening") {
      setThinking(false);
    }
  }, [streaming.state]);

  const refreshStatus = useCallback(async () => {
    try {
      setStatus(await api.status());
    } catch {
      setStatus(null);
    }
  }, []);

  useEffect(() => {
    refreshStatus();
    api.getPersonality().then(setTraits).catch(() => undefined);
    const timer = setInterval(refreshStatus, 15000);
    return () => clearInterval(timer);
  }, [refreshStatus]);

  const sendText = useCallback(
    async (text: string) => {
      const clean = text.trim();
      if (!clean) return;
      append({ role: "user", text: clean });
      setThinking(true);
      try {
        const result = await api.text(
          clean,
          attached.map((item) => item.id),
        );
        append({ role: "luna", text: result.text || "(sin respuesta)", intent: result.intent });
        setStatus((prev) =>
          prev
            ? {
                ...prev,
                conversational_mode: result.conversational_mode,
                voice_mode: result.voice_mode,
              }
            : prev,
        );
        // Typed control phrases switch hands-free mode exactly like voice ones.
        if (result.voice_mode && !streaming.alwaysListening) {
          streaming.setAlwaysListening(true);
          if (!streaming.recording) void streaming.start();
        } else if (!result.voice_mode && streaming.alwaysListening) {
          streaming.setAlwaysListening(false);
          if (streaming.recording) void streaming.stop();
        }
        if (!mutedRef.current && result.text) {
          const wav = await api.synthesizeWav(result.text).catch(() => null);
          if (wav) await audio.playBlob(wav);
        }
      } catch {
        append({
          role: "system",
          text: "No pude contactar con el núcleo de Luna. ¿Está «luna serve» en marcha?",
        });
      } finally {
        setThinking(false);
      }
    },
    [append, audio, attached, streaming],
  );

  const uploadFiles = useCallback(
    async (files: FileList | null) => {
      if (!files || files.length === 0) return;
      for (const file of Array.from(files)) {
        try {
          const info = await api.uploadFile(file);
          setAttached((prev) => [...prev, { id: info.id, name: info.name, chars: info.chars }]);
          append({
            role: "system",
            text: `📄 Adjuntado ${info.name} (${info.chars} caracteres)`,
          });
        } catch (err) {
          append({
            role: "system",
            text: `No pude adjuntar ${file.name}: ${err instanceof Error ? err.message : "error"}`,
          });
        }
      }
    },
    [append],
  );

  const detach = useCallback((id: string) => {
    setAttached((prev) => prev.filter((item) => item.id !== id));
    void api.deleteFile(id).catch(() => undefined);
  }, []);

  const submit = useCallback(
    async (event: React.FormEvent) => {
      event.preventDefault();
      const text = input;
      setInput("");
      await sendText(text);
    },
    [input, sendText],
  );

  const startRecording = useCallback(async () => {
    if (thinking) return;
    await streaming.start();
  }, [streaming, thinking]);

  const stopRecording = useCallback(async () => {
    const finalized = await streaming.stop();
    if (finalized) setThinking(true);
  }, [streaming]);

  const toggleAlwaysListening = useCallback(async () => {
    const next = !streaming.alwaysListening;
    try {
      await api.toggleVoiceMode(next);
    } catch {
      append({ role: "system", text: "No pude cambiar el modo de voz." });
      return;
    }
    setStatus((prev) => (prev ? { ...prev, voice_mode: next } : prev));
    streaming.setAlwaysListening(next);
    if (next && !streaming.recording) void streaming.start();
    if (!next && streaming.recording) void streaming.stop();
  }, [append, streaming]);

  const toggleMode = useCallback(async () => {
    try {
      const result = await api.toggleMode();
      setStatus((prev) =>
        prev ? { ...prev, conversational_mode: result.conversational_mode } : prev,
      );
      append({
        role: "system",
        text: result.conversational_mode ? "Modo charla activado." : "Modo normal activado.",
      });
    } catch {
      append({ role: "system", text: "No pude cambiar de modo." });
    }
  }, [append]);

  const saveTraits = useCallback(async (patch: Partial<PersonalityTraits>) => {
    const updated = await api.updatePersonality(patch);
    setTraits(updated);
    setSettingsOpen(false);
  }, []);

  // Keyboard shortcuts
  useEffect(() => {
    const isTypingTarget = (target: EventTarget | null) => {
      const el = target as HTMLElement | null;
      return !!el && ["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName);
    };

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape" && settingsOpen) {
        setSettingsOpen(false);
        return;
      }
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        inputRef.current?.focus();
        return;
      }
      if (event.code === "Space" && !event.repeat && !isTypingTarget(event.target) && !settingsOpen) {
        event.preventDefault();
        // Space is push-to-talk only; hands-free mode owns the mic otherwise.
        if (!streaming.alwaysListening) void startRecording();
      }
    };

    const onKeyUp = (event: KeyboardEvent) => {
      if (event.code === "Space" && !isTypingTarget(event.target) && !settingsOpen) {
        if (!streaming.alwaysListening) void stopRecording();
      }
    };

    // Releasing space outside the window never fires keyup: cancel the turn.
    const onBlur = () => {
      if (!streaming.alwaysListening) void streaming.stop();
    };

    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    window.addEventListener("blur", onBlur);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      window.removeEventListener("blur", onBlur);
    };
  }, [startRecording, stopRecording, settingsOpen, streaming]);

  const busy = thinking || streaming.state === "thinking" || streaming.state === "speaking";
  const transcriptPreview = liveTranscript || streaming.partial;

  return (
    <div className="app">
      <StatusBar
        status={status}
        theme={theme}
        onCycleTheme={cycleTheme}
        onToggleMode={toggleMode}
        onOpenSettings={() => setSettingsOpen(true)}
        onClearConversation={clear}
      />

      <Chat messages={messages} thinking={thinking} />

      <div className="voice-dock">
        <Waveform analyser={streaming.analyser} active={streaming.recording || streaming.state === "speaking"} />
        <div className="voice-status">
          <span className={`voice-state voice-${streaming.state}`}>
            {STATE_LABEL[streaming.state] ?? streaming.state}
          </span>
          {transcriptPreview ? <span className="voice-transcript">«{transcriptPreview}»</span> : null}
        </div>
        <button
          className={`always-toggle ${streaming.alwaysListening ? "always-on" : ""}`}
          onClick={toggleAlwaysListening}
          title="Escucha continua con palabra de activación (también: «Luna, modo voz total»)"
        >
          {streaming.alwaysListening ? "Voz total" : "Push-to-talk"}
        </button>
      </div>

      <form className="composer" onSubmit={submit}>
        <button
          type="button"
          className="icon-button"
          title="Adjuntar archivo de texto"
          onClick={() => fileInputRef.current?.click()}
        >
          📎
        </button>
        <input
          ref={fileInputRef}
          type="file"
          hidden
          multiple
          accept=".txt,.md,.markdown,.json,.csv,.log,.py,.toml,.yaml,.yml"
          onChange={(event) => {
            void uploadFiles(event.target.files);
            event.target.value = "";
          }}
        />
        <MicButton
          recording={streaming.recording}
          disabled={(busy && !streaming.recording) || streaming.alwaysListening}
          onPressStart={startRecording}
          onPressEnd={stopRecording}
        />
        <input
          ref={inputRef}
          className="composer-input"
          placeholder="Escribe o mantén espacio para hablar…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={thinking}
        />
        <button className="button-primary" type="submit" disabled={thinking || !input.trim()}>
          Enviar
        </button>
        <button
          type="button"
          className={`icon-button ${muted ? "is-muted" : ""}`}
          title={muted ? "Activar voz" : "Silenciar voz"}
          onClick={() => setMuted((m) => !m)}
        >
          {muted ? "🔇" : "🔊"}
        </button>
      </form>

      {attached.length > 0 ? (
        <div className="attachments">
          {attached.map((item) => (
            <span key={item.id} className="attachment-chip">
              📄 {item.name}
              <button type="button" onClick={() => detach(item.id)} title="Quitar">
                ×
              </button>
            </span>
          ))}
        </div>
      ) : null}

      {streaming.error || audio.error ? (
        <div className="error-toast">{streaming.error ?? audio.error}</div>
      ) : null}

      <SettingsModal
        open={settingsOpen}
        traits={traits}
        onClose={() => setSettingsOpen(false)}
        onSave={saveTraits}
        onExportJson={exportJson}
        onExportMarkdown={exportMarkdown}
      />
    </div>
  );
}
