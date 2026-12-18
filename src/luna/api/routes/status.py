"""Status routes."""

import time

from fastapi import APIRouter, Depends

from luna.api.models import StatusResponse
from luna.service import LunaService

router = APIRouter(prefix="/api", tags=["status"])

_START_TIME = time.time()


def get_service() -> LunaService:
    raise NotImplementedError


@router.get("/status", response_model=StatusResponse)
async def get_status(service: LunaService = Depends(get_service)) -> StatusResponse:
    """Get current Luna status."""
    status = service.get_status(uptime_seconds=time.time() - _START_TIME)
    return StatusResponse(
        online=status.online,
        backend=status.backend.value,
        mode=status.mode.value,
        conversational_mode=status.conversational_mode,
        version=status.version,
        uptime_seconds=status.uptime_seconds,
        voice_mode=status.voice_mode,
    )
