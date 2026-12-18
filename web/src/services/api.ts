import type {
  PersonalityTraits,
  StatusResponse,
  TextResponse,
  VoiceTurnResponse,
} from "../types/api";

const BASE = "";

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const detail = await res.text().catch(() => "");
    throw new Error(`HTTP ${res.status}: ${detail}`);
  }
  return (await res.json()) as T;
}

export const api = {
  async status(): Promise<StatusResponse> {
    return json<StatusResponse>(await fetch(`${BASE}/api/status`));
  },

  async text(text: string, fileIds?: string[]): Promise<TextResponse> {
    return json<TextResponse>(
      await fetch(`${BASE}/api/text`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, file_ids: fileIds ?? null }),
      }),
    );
  },

  async uploadFile(file: File): Promise<{ id: string; name: string; chars: number; preview: string }> {
    const form = new FormData();
    form.append("file", file);
    return json(await fetch(`${BASE}/api/files`, { method: "POST", body: form }));
  },

  async listFiles(): Promise<Array<{ id: string; name: string; chars: number }>> {
    return json(await fetch(`${BASE}/api/files`));
  },

  async deleteFile(id: string): Promise<void> {
    await fetch(`${BASE}/api/files/${id}`, { method: "DELETE" });
  },

  async toggleMode(enabled?: boolean): Promise<{ conversational_mode: boolean }> {
    return json(
      await fetch(`${BASE}/api/mode/toggle`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enabled: enabled ?? null }),
      }),
    );
  },

  async toggleVoiceMode(enabled?: boolean): Promise<{ voice_mode: boolean }> {
    return json(
      await fetch(`${BASE}/api/mode/voice`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enabled: enabled ?? null }),
      }),
    );
  },

  async getPersonality(): Promise<PersonalityTraits> {
    return json<PersonalityTraits>(await fetch(`${BASE}/api/personality`));
  },

  async updatePersonality(patch: Partial<PersonalityTraits>): Promise<PersonalityTraits> {
    return json<PersonalityTraits>(
      await fetch(`${BASE}/api/personality`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(patch),
      }),
    );
  },

  async voiceTurn(wavBlob: Blob): Promise<VoiceTurnResponse> {
    const form = new FormData();
    form.append("audio", wavBlob, "turn.wav");
    return json<VoiceTurnResponse>(
      await fetch(`${BASE}/api/voice/turn`, { method: "POST", body: form }),
    );
  },

  async synthesizeWav(text: string): Promise<Blob> {
    const res = await fetch(`${BASE}/api/tts`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    if (!res.ok) throw new Error(`TTS failed: ${res.status}`);
    return await res.blob();
  },
};
