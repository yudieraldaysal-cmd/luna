"""Text processing routes."""

from fastapi import APIRouter, Depends, HTTPException

from luna.api.models import TextRequest, TextResponse
from luna.service import LunaService

router = APIRouter(prefix="/api", tags=["text"])


def get_service() -> LunaService:
    """Dependency to get LunaService instance from app state."""
    from fastapi import Request
    # This will be overridden by the main app
    raise NotImplementedError


@router.post("/text", response_model=TextResponse)
async def process_text(
    request: TextRequest,
    service: LunaService = Depends(get_service),
) -> TextResponse:
    """Process text input and return Luna's response."""
    try:
        context = service.build_context(request.file_ids)
        result = service.handle_text(request.text, context=context)
        return TextResponse(
            text=result.text,
            intent=result.intent,
            backend=result.backend.value,
            mode=result.mode.value,
            conversational_mode=result.conversational_mode,
            voice_mode=result.voice_mode,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
