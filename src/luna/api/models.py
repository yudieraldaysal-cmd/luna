"""Pydantic models for Luna Web API."""

from dataclasses import asdict
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class TextRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    file_ids: list[str] | None = None


class TextResponse(BaseModel):
    text: str
    intent: str
    backend: str
    mode: str
    conversational_mode: bool
    voice_mode: bool = False


class StatusResponse(BaseModel):
    online: bool
    backend: str
    mode: str
    conversational_mode: bool
    version: str = "0.1.0"
    uptime_seconds: float = 0.0
    voice_mode: bool = False


class PersonalityTraits(BaseModel):
    humor: str = "moderate"
    sarcasm: str = "low"
    curiosity: str = "moderate"
    amability: str = "high"
    seriousness: str = "moderate"


class PersonalityUpdate(BaseModel):
    humor: Optional[str] = None
    sarcasm: Optional[str] = None
    curiosity: Optional[str] = None
    amability: Optional[str] = None
    seriousness: Optional[str] = None


class ModeToggleRequest(BaseModel):
    enabled: Optional[bool] = None  # None = toggle


class ModeToggleResponse(BaseModel):
    conversational_mode: bool


class VoiceModeRequest(BaseModel):
    enabled: Optional[bool] = None  # None = toggle


class VoiceModeResponse(BaseModel):
    voice_mode: bool


class VoiceStartResponse(BaseModel):
    session_id: str


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None


# WebSocket message types
class WSClientMessage(BaseModel):
    type: str
    # For audio chunks, data is sent as binary, not JSON
    # These fields are for control messages
    sample_rate: Optional[int] = None
    session_id: Optional[str] = None


class WSServerMessage(BaseModel):
    type: str
    text: Optional[str] = None
    intent: Optional[str] = None
    state: Optional[str] = None  # listening, thinking, speaking
    partial: Optional[bool] = None
    session_id: Optional[str] = None
