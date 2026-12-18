"""Mode toggle routes (conversational and hands-free voice)."""

from fastapi import APIRouter, Depends

from luna.api.models import (
    ModeToggleRequest,
    ModeToggleResponse,
    VoiceModeRequest,
    VoiceModeResponse,
)
from luna.service import LunaService

router = APIRouter(prefix="/api", tags=["mode"])


def get_service() -> LunaService:
    raise NotImplementedError


@router.post("/mode/toggle", response_model=ModeToggleResponse)
async def toggle_conversational_mode(
    request: ModeToggleRequest,
    service: LunaService = Depends(get_service),
) -> ModeToggleResponse:
    """Toggle or set conversational mode."""
    if request.enabled is None:
        enabled = service.toggle_conversational()
    else:
        service.set_conversational(request.enabled)
        enabled = request.enabled

    return ModeToggleResponse(conversational_mode=enabled)


@router.post("/mode/voice", response_model=VoiceModeResponse)
async def toggle_voice_mode(
    request: VoiceModeRequest,
    service: LunaService = Depends(get_service),
) -> VoiceModeResponse:
    """Toggle or set hands-free (total voice) mode."""
    if request.enabled is None:
        enabled = service.toggle_voice_mode()
    else:
        service.set_voice_mode(request.enabled)
        enabled = request.enabled

    return VoiceModeResponse(voice_mode=enabled)
