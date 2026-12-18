import type { StatusResponse } from "../types/api";
import type { Theme } from "../hooks/useTheme";

interface Props {
  status: StatusResponse | null;
  theme: Theme;
  onCycleTheme: () => void;
  onToggleMode: () => void;
  onOpenSettings: () => void;
  onClearConversation: () => void;
}

const THEME_ICON: Record<Theme, string> = { dark: "🌙", light: "☀️", auto: "🌗" };

export function StatusBar({
  status,
  theme,
  onCycleTheme,
  onToggleMode,
  onOpenSettings,
  onClearConversation,
}: Props) {
  const online = status?.online ?? false;
  const backend = status?.backend ?? "rules";
  const conversational = status?.conversational_mode ?? false;

  return (
    <header className="status-bar">
      <div className="brand">
        <span className="brand-dot" />
        <span className="brand-name">Luna</span>
      </div>

      <div className="status-chips">
        <span className={`chip ${online ? "chip-online" : "chip-offline"}`}>
          {online ? "En línea" : "Sin conexión"}
        </span>
        <span className="chip chip-backend">
          {backend === "remote" ? "Modelo remoto" : backend === "local" ? "Modelo local" : "Reglas"}
        </span>
        {status?.voice_mode ? <span className="chip chip-online">Voz total</span> : null}
      </div>

      <div className="status-actions">
        <button
          className={`mode-toggle ${conversational ? "mode-on" : ""}`}
          onClick={onToggleMode}
          title="Alternar modo charla"
        >
          {conversational ? "Modo charla" : "Modo normal"}
        </button>
        <button className="icon-button" onClick={onClearConversation} title="Limpiar conversación">
          🗑
        </button>
        <button className="icon-button" onClick={onCycleTheme} title={`Tema: ${theme}`}>
          {THEME_ICON[theme]}
        </button>
        <button className="icon-button" onClick={onOpenSettings} title="Configuración">
          ⚙
        </button>
      </div>
    </header>
  );
}
