interface Props {
  recording: boolean;
  disabled: boolean;
  onPressStart: () => void;
  onPressEnd: () => void;
}

export function MicButton({ recording, disabled, onPressStart, onPressEnd }: Props) {
  return (
    <button
      className={`mic-button ${recording ? "mic-recording" : ""}`}
      disabled={disabled}
      onMouseDown={onPressStart}
      onMouseUp={onPressEnd}
      onMouseLeave={() => recording && onPressEnd()}
      onTouchStart={(e) => {
        e.preventDefault();
        onPressStart();
      }}
      onTouchEnd={(e) => {
        e.preventDefault();
        onPressEnd();
      }}
      title="Mantén pulsado para hablar"
    >
      {recording ? "🔴" : "🎙️"}
      <span className="mic-label">{recording ? "Escuchando…" : "Mantén para hablar"}</span>
    </button>
  );
}
