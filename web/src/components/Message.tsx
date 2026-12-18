import type { ChatMessage } from "../types/api";

interface Props {
  message: ChatMessage;
}

export function Message({ message }: Props) {
  const time = new Date(message.timestamp).toLocaleTimeString("es-ES", {
    hour: "2-digit",
    minute: "2-digit",
  });

  return (
    <div className={`message message-${message.role}`}>
      <div className="message-bubble">
        <div className="message-text">{message.text}</div>
        <div className="message-meta">
          {message.role === "luna" ? "Luna" : message.role === "user" ? "Tú" : "Sistema"} · {time}
          {message.intent ? <span className="message-intent">{message.intent}</span> : null}
        </div>
      </div>
    </div>
  );
}
