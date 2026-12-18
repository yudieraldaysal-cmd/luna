import { useEffect, useState } from "react";

import type { PersonalityTraits } from "../types/api";

interface Props {
  open: boolean;
  traits: PersonalityTraits | null;
  onClose: () => void;
  onSave: (traits: Partial<PersonalityTraits>) => Promise<void>;
  onExportJson: () => void;
  onExportMarkdown: () => void;
}

const LEVELS = ["low", "moderate", "high"];

export function SettingsModal({
  open,
  traits,
  onClose,
  onSave,
  onExportJson,
  onExportMarkdown,
}: Props) {
  const [draft, setDraft] = useState<PersonalityTraits | null>(traits);
  const [saving, setSaving] = useState(false);

  useEffect(() => setDraft(traits), [traits]);

  if (!open || !draft) return null;

  const fields: Array<{ key: keyof PersonalityTraits; label: string }> = [
    { key: "humor", label: "Humor" },
    { key: "sarcasm", label: "Sarcasmo" },
    { key: "curiosity", label: "Curiosidad" },
    { key: "amability", label: "Amabilidad" },
    { key: "seriousness", label: "Seriedad" },
  ];

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h2 className="modal-title">Personalidad de Luna</h2>
        <p className="modal-sub">Estos rasgos se guardan en luna_base.toml y se aplican al reiniciar la conversación.</p>

        {fields.map(({ key, label }) => (
          <label key={key} className="trait-row">
            <span className="trait-label">{label}</span>
            <select
              className="trait-select"
              value={draft[key]}
              onChange={(e) => setDraft({ ...draft, [key]: e.target.value })}
            >
              {LEVELS.map((level) => (
                <option key={level} value={level}>
                  {level === "low" ? "Bajo" : level === "moderate" ? "Medio" : "Alto"}
                </option>
              ))}
            </select>
          </label>
        ))}

        <div className="modal-section">
          <span className="modal-section-title">Conversación</span>
          <div className="modal-export">
            <button className="button-ghost" onClick={onExportJson}>
              Exportar JSON
            </button>
            <button className="button-ghost" onClick={onExportMarkdown}>
              Exportar Markdown
            </button>
          </div>
        </div>

        <div className="modal-actions">
          <button className="button-ghost" onClick={onClose} disabled={saving}>
            Cancelar
          </button>
          <button
            className="button-primary"
            disabled={saving}
            onClick={async () => {
              setSaving(true);
              try {
                await onSave(draft);
              } finally {
                setSaving(false);
              }
            }}
          >
            {saving ? "Guardando…" : "Guardar"}
          </button>
        </div>
      </div>
    </div>
  );
}
