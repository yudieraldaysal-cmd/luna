import { useCallback, useEffect, useRef, useState } from "react";

export type AudioState = "idle" | "listening" | "transcribing" | "thinking" | "speaking";

export interface FinalTurn {
  transcript: string;
  response: string;
  intent: string;
  backend: string;
  voiceMode: boolean;
  conversationalMode: boolean;
}

const TARGET_RATE = 16000;
const FLUSH_MS = 250;
const PARTIAL_INTERVAL_MS = 1200;
const RESTART_DELAY_MS = 300;

function resampleTo16k(input: Float32Array, sourceRate: number): Float32Array {
  if (sourceRate === TARGET_RATE) return input;
  const ratio = sourceRate / TARGET_RATE;
  const outLength = Math.floor(input.length / ratio);
  const output = new Float32Array(outLength);
  for (let i = 0; i < outLength; i++) {
    const pos = i * ratio;
    const left = Math.floor(pos);
    const right = Math.min(left + 1, input.length - 1);
    const frac = pos - left;
    output[i] = input[left] * (1 - frac) + input[right] * frac;
  }
  return output;
}

function toInt16Bytes(samples: Float32Array): Uint8Array {
  const buffer = new ArrayBuffer(samples.length * 2);
  const view = new DataView(buffer);
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return new Uint8Array(buffer);
}

function wsUrl(): string {
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${window.location.host}/api/ws/audio`;
}

function mergeChunks(chunks: Float32Array[]): Float32Array {
  const total = chunks.reduce((acc, c) => acc + c.length, 0);
  const merged = new Float32Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    merged.set(chunk, offset);
    offset += chunk.length;
  }
  return merged;
}

export function useStreamingAudio(
  onFinal: (turn: FinalTurn) => void,
  onUserSpeech?: (text: string) => void,
  shouldPlay?: () => boolean,
) {
  const [recording, setRecording] = useState(false);
  const [partial, setPartial] = useState("");
  const [state, setState] = useState<AudioState>("idle");
  const [error, setError] = useState<string | null>(null);
  const [analyser, setAnalyser] = useState<AnalyserNode | null>(null);
  const [alwaysListening, setAlwaysListeningState] = useState(false);

  // Refs mirror the state so callbacks never act on a stale render.
  const alwaysListeningRef = useRef(false);
  const recordingRef = useRef(false);
  const startingRef = useRef(false);
  const stopRequestedRef = useRef(false);
  const restartTimerRef = useRef<number | null>(null);
  const speakingRef = useRef(false);
  const restartRef = useRef<(() => Promise<void>) | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const autoStopRef = useRef<(() => Promise<boolean>) | null>(null);
  const ctxRef = useRef<AudioContext | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const processorRef = useRef<ScriptProcessorNode | null>(null);
  const pendingRef = useRef<Float32Array[]>([]);
  const flushTimerRef = useRef<number | null>(null);
  const partialTimerRef = useRef<number | null>(null);
  const onFinalRef = useRef(onFinal);
  const onUserSpeechRef = useRef(onUserSpeech);
  const shouldPlayRef = useRef(shouldPlay);

  useEffect(() => {
    onFinalRef.current = onFinal;
    onUserSpeechRef.current = onUserSpeech;
    shouldPlayRef.current = shouldPlay;
  }, [onFinal, onUserSpeech, shouldPlay]);

  const setAlwaysListening = useCallback((value: boolean) => {
    alwaysListeningRef.current = value;
    setAlwaysListeningState(value);
  }, []);

  const sendControl = useCallback((payload: Record<string, unknown>) => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(payload));
  }, []);

  const clearRestartTimer = useCallback(() => {
    if (restartTimerRef.current !== null) {
      window.clearTimeout(restartTimerRef.current);
      restartTimerRef.current = null;
    }
  }, []);

  const scheduleRestart = useCallback(
    (delay = RESTART_DELAY_MS) => {
      if (!alwaysListeningRef.current) return;
      clearRestartTimer();
      restartTimerRef.current = window.setTimeout(() => {
        restartTimerRef.current = null;
        if (!alwaysListeningRef.current) return;
        if (recordingRef.current || startingRef.current) return;
        // Never open the mic on top of Luna's own reply.
        if (speakingRef.current) {
          scheduleRestart(250);
          return;
        }
        void restartRef.current?.();
      }, delay);
    },
    [clearRestartTimer],
  );

  const openSocket = useCallback(
    () =>
      new Promise<WebSocket>((resolve, reject) => {
        const ws = new WebSocket(wsUrl());
        ws.binaryType = "arraybuffer";
        const timeout = window.setTimeout(() => reject(new Error("websocket timeout")), 4000);

        ws.onopen = () => {
          window.clearTimeout(timeout);
          resolve(ws);
        };
        ws.onerror = () => {
          window.clearTimeout(timeout);
          reject(new Error("websocket error"));
        };
        ws.onclose = () => {
          setState("idle");
        };
        ws.onmessage = async (event) => {
          if (typeof event.data === "string") {
            const data = JSON.parse(event.data);
            switch (data.type) {
              case "partial":
                setPartial(data.text ?? "");
                if (data.text) onUserSpeechRef.current?.(data.text);
                break;
              case "final": {
                setPartial("");
                const voiceMode = Boolean(data.voice_mode);
                setAlwaysListening(voiceMode);
                onFinalRef.current({
                  transcript: data.transcript ?? "",
                  response: data.response ?? "",
                  intent: data.intent ?? "",
                  backend: data.backend ?? "",
                  voiceMode,
                  conversationalMode: Boolean(data.conversational_mode),
                });
                break;
              }
              case "state":
                setState(data.state ?? "idle");
                // A finished turn returns to idle: resume hands-free listening.
                if (data.state === "idle") scheduleRestart();
                break;
              case "no_wake":
                setState("listening");
                if (alwaysListeningRef.current) scheduleRestart(250);
                break;
              case "error":
                setError(data.error ?? "audio error");
                break;
              default:
                break;
            }
            return;
          }

          if (shouldPlayRef.current && !shouldPlayRef.current()) return;

          // Binary frame: WAV reply
          const arrayBuffer = event.data as ArrayBuffer;
          try {
            speakingRef.current = true;
            const context = new AudioContext();
            const node = context.createAnalyser();
            node.fftSize = 256;
            const source = context.createBufferSource();
            const decoded = await context.decodeAudioData(arrayBuffer.slice(0));
            source.buffer = decoded;
            source.connect(node);
            node.connect(context.destination);
            setAnalyser(node);
            source.onended = () => {
              speakingRef.current = false;
              setAnalyser(null);
              context.close().catch(() => {});
            };
            source.start();
          } catch {
            speakingRef.current = false;
            setError("no pude reproducir la respuesta");
          }
        };
      }),
    [scheduleRestart, setAlwaysListening],
  );

  const start = useCallback(async (): Promise<void> => {
    if (recordingRef.current || startingRef.current) return;
    startingRef.current = true;
    stopRequestedRef.current = false;
    clearRestartTimer();
    setError(null);
    setPartial("");

    let stream: MediaStream | null = null;
    let context: AudioContext | null = null;
    let processor: ScriptProcessorNode | null = null;
    let micAnalyser: AnalyserNode | null = null;

    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
      });
      context = new AudioContext();
      await context.resume().catch(() => undefined);
      const source = context.createMediaStreamSource(stream);
      processor = context.createScriptProcessor(4096, 1, 1);

      // The key may have been released while the browser was asking for the mic.
      if (stopRequestedRef.current) {
        processor.disconnect();
        stream.getTracks().forEach((track) => track.stop());
        await context.close().catch(() => {});
        return;
      }

      if (!wsRef.current || wsRef.current.readyState > WebSocket.OPEN) {
        wsRef.current = await openSocket();
      }
      // The key may also have been released while the socket was opening.
      if (stopRequestedRef.current) {
        processor.disconnect();
        stream.getTracks().forEach((track) => track.stop());
        await context.close().catch(() => {});
        return;
      }
      sendControl({ type: "start" });

      const sourceRate = context.sampleRate;
      pendingRef.current = [];
      let silenceBlocks = 0;
      let speechBlocks = 0;
      const blockMs = (4096 / sourceRate) * 1000;

      processor.onaudioprocess = (event) => {
        const data = event.inputBuffer.getChannelData(0);
        pendingRef.current.push(new Float32Array(data));

        if (!alwaysListeningRef.current) return;

        let sum = 0;
        for (let i = 0; i < data.length; i += 4) sum += data[i] * data[i];
        const rms = Math.sqrt(sum / (data.length / 4));
        const speech = rms > 0.018;

        if (speech) {
          speechBlocks += 1;
          silenceBlocks = 0;
        } else if (speechBlocks > 0) {
          silenceBlocks += 1;
          const silenceMs = silenceBlocks * blockMs;
          const speechMs = speechBlocks * blockMs;
          if (silenceMs >= 850 && speechMs >= 300) {
            void autoStopRef.current?.();
          }
        }
      };

      source.connect(processor);
      processor.connect(context.destination);

      micAnalyser = context.createAnalyser();
      micAnalyser.fftSize = 256;
      source.connect(micAnalyser);

      streamRef.current = stream;
      ctxRef.current = context;
      processorRef.current = processor;
      setAnalyser(micAnalyser);

      flushTimerRef.current = window.setInterval(() => {
        const chunks = pendingRef.current;
        if (chunks.length === 0) return;
        pendingRef.current = [];
        const ws = wsRef.current;
        if (ws && ws.readyState === WebSocket.OPEN) {
          ws.send(toInt16Bytes(resampleTo16k(mergeChunks(chunks), sourceRate)));
        }
      }, FLUSH_MS);

      partialTimerRef.current = window.setInterval(() => {
        sendControl({ type: "partial" });
      }, PARTIAL_INTERVAL_MS);

      recordingRef.current = true;
      setRecording(true);
      setState("listening");
    } catch (err) {
      processor?.disconnect();
      stream?.getTracks().forEach((track) => track.stop());
      await context?.close().catch(() => {});
      setError(err instanceof Error ? err.message : "microphone unavailable");
      setState("idle");
    } finally {
      startingRef.current = false;
      stopRequestedRef.current = false;
    }
  }, [clearRestartTimer, openSocket, sendControl]);

  /**
   * Stop capturing. Returns true when a recorded turn was finalized (the server
   * will answer), false when the press was cancelled before the mic was ready.
   */
  const stop = useCallback(async (): Promise<boolean> => {
    if (startingRef.current && !recordingRef.current) {
      // Released before getUserMedia resolved: cancel silently, no turn.
      stopRequestedRef.current = true;
      return false;
    }
    if (!recordingRef.current) return false;

    clearRestartTimer();

    if (flushTimerRef.current !== null) {
      window.clearInterval(flushTimerRef.current);
      flushTimerRef.current = null;
    }
    if (partialTimerRef.current !== null) {
      window.clearInterval(partialTimerRef.current);
      partialTimerRef.current = null;
    }

    // Flush remaining audio before stopping
    const chunks = pendingRef.current;
    pendingRef.current = [];
    if (chunks.length > 0) {
      const rate = ctxRef.current?.sampleRate ?? TARGET_RATE;
      const ws = wsRef.current;
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(toInt16Bytes(resampleTo16k(mergeChunks(chunks), rate)));
      }
    }

    processorRef.current?.disconnect();
    processorRef.current = null;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    await ctxRef.current?.close().catch(() => {});
    ctxRef.current = null;
    setAnalyser(null);
    recordingRef.current = false;
    setRecording(false);
    setState("thinking");

    sendControl({ type: "stop", wake_gate: alwaysListeningRef.current });
    return true;
  }, [clearRestartTimer, sendControl]);

  useEffect(() => {
    restartRef.current = start;
  }, [start]);

  useEffect(() => {
    autoStopRef.current = () => stop();
  }, [stop]);

  // Turning hands-free mode off must cancel any scheduled restart.
  useEffect(() => {
    if (!alwaysListening) clearRestartTimer();
  }, [alwaysListening, clearRestartTimer]);

  useEffect(
    () => () => {
      clearRestartTimer();
      wsRef.current?.close();
    },
    [clearRestartTimer],
  );

  return {
    recording,
    partial,
    state,
    error,
    analyser,
    start,
    stop,
    alwaysListening,
    setAlwaysListening,
  };
}
