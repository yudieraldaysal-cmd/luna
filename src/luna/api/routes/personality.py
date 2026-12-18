"""Personality routes."""

from fastapi import APIRouter, Depends, HTTPException

from luna.api.models import PersonalityTraits, PersonalityUpdate
from luna.service import LunaService

router = APIRouter(prefix="/api", tags=["personality"])


def get_service() -> LunaService:
    from fastapi import Request
    raise NotImplementedError


@router.get("/personality", response_model=PersonalityTraits)
async def get_personality(service: LunaService = Depends(get_service)) -> PersonalityTraits:
    """Get current personality traits."""
    traits = service.get_personality_traits()
    return PersonalityTraits(**traits)


@router.patch("/personality", response_model=PersonalityTraits)
async def update_personality(
    update: PersonalityUpdate,
    service: LunaService = Depends(get_service),
) -> PersonalityTraits:
    """Update personality traits (persists to TOML)."""
    # Apply updates
    current = service.get_personality_traits()
    for key, value in update.model_dump(exclude_unset=True).items():
        if value is not None:
            current[key] = value

    # Write to TOML file
    import tomllib
    import tomli_w

    from luna import config

    personality_file = config.BASE_DIR / "assets" / "personality" / "luna_base.toml"

    try:
        if personality_file.exists():
            with open(personality_file, "rb") as f:
                data = tomllib.load(f)
        else:
            data = {}

        data["traits"] = current

        with open(personality_file, "wb") as f:
            tomli_w.dump(data, f)

        # Reload service personality
        service.update_personality_traits(current)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update personality: {e}")

    return PersonalityTraits(**current)
