export interface TextResponse {
  text: string;
  intent: string;
  backend: string;
  mode: string;
  conversational_mode: boolean;
  voice_mode: boolean;
}

export interface StatusResponse {
  online: boolean;
  backend: string;
  mode: string;
  conversational_mode: boolean;
  version: string;
  uptime_seconds: number;
  voice_mode: boolean;
}

export interface PersonalityTraits {
  humor: string;
  sarcasm: string;
  curiosity: string;
  amability: string;
  seriousness: string;
}

export interface VoiceTurnResponse {
  transcript: string;
  response: string;
  intent: string;
  backend: string;
  audio_base64: string;
}

export type MessageRole = "user" | "luna" | "system";

export interface ChatMessage {
  id: string;
  role: MessageRole;
  text: string;
  intent?: string;
  timestamp: number;
}
