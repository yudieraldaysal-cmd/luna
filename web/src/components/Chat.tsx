import { useEffect, useRef } from "react";

import type { ChatMessage } from "../types/api";
import { Message } from "./Message";

interface Props {
  messages: ChatMessage[];
  thinking: boolean;
}

export function Chat({ messages, thinking }: Props) {
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, thinking]);

  return (
    <main className="chat">
      {messages.length === 0 ? (
        <div className="chat-empty">
          <p className="chat-empty-title">Hola, soy Luna.</p>
          <p className="chat-empty-sub">
            Di «Luna» si usas el modo voz, o escríbeme aquí abajo.
          </p>
        </div>
      ) : (
        messages.map((message) => <Message key={message.id} message={message} />)
      )}
      {thinking ? (
        <div className="message message-luna">
          <div className="message-bubble typing">
            <span />
            <span />
            <span />
          </div>
        </div>
      ) : null}
      <div ref={bottomRef} />
    </main>
  );
}
