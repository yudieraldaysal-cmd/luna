import { useCallback, useEffect, useRef, useState } from "react";

import type { ChatMessage } from "../types/api";

const STORAGE_KEY = "luna.conversation.v1";
const CHANNEL_NAME = "luna.conversation";

function load(): ChatMessage[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(
      (item): item is ChatMessage =>
        typeof item?.text === "string" && typeof item?.role === "string",
    );
  } catch {
    return [];
  }
}

export function useConversationStorage() {
  const [messages, setMessages] = useState<ChatMessage[]>(load);
  const channelRef = useRef<BroadcastChannel | null>(null);
  const applyingRemoteRef = useRef(false);

  useEffect(() => {
    if (typeof BroadcastChannel === "undefined") return;
    const channel = new BroadcastChannel(CHANNEL_NAME);
    channelRef.current = channel;
    channel.onmessage = (event) => {
      if (Array.isArray(event.data?.messages)) {
        applyingRemoteRef.current = true;
        setMessages(event.data.messages);
      }
    };
    return () => {
      channel.close();
      channelRef.current = null;
    };
  }, []);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(messages.slice(-200)));
    } catch {
      /* quota exceeded: ignore */
    }

    if (!applyingRemoteRef.current && channelRef.current) {
      channelRef.current.postMessage({ messages: messages.slice(-200) });
    }
    applyingRemoteRef.current = false;
  }, [messages]);

  const clear = useCallback(() => setMessages([]), []);

  const exportJson = useCallback(() => {
    const blob = new Blob([JSON.stringify(messages, null, 2)], { type: "application/json" });
    download(blob, `luna-conversacion-${stamp()}.json`);
  }, [messages]);

  const exportMarkdown = useCallback(() => {
    const lines = messages.map((m) => {
      const who = m.role === "user" ? "**Tú**" : m.role === "luna" ? "**Luna**" : "_sistema_";
      const time = new Date(m.timestamp).toLocaleString("es-ES");
      return `${who} (${time}):\n${m.text}\n`;
    });
    const blob = new Blob([`# Conversación con Luna\n\n${lines.join("\n")}`], {
      type: "text/markdown",
    });
    download(blob, `luna-conversacion-${stamp()}.md`);
  }, [messages]);

  return { messages, setMessages, clear, exportJson, exportMarkdown };
}

function stamp(): string {
  return new Date().toISOString().slice(0, 10);
}

function download(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}
