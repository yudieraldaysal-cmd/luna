"""Default phrase source shared by every adapter (CLI voice loop and web service)."""

from luna import config
from luna.domain.phrases import (
    PhrasePools,
    PhraseSource,
    StaticPhraseSource,
    TimeBucket,
    TimeBucketPhraseSource,
)
from luna.domain.router import Router


def default_phrase_source(router: Router) -> PhraseSource:
    """Build the phrase source for the router's language (time-aware in Spanish)."""
    pools = PhrasePools(
        default_prompts=router.prompt_variants,
        unsure=router.unsure_variants,
        exits=config.FOREGROUND_EXIT_PHRASES,
        conversational_enable=config.CONVERSATIONAL_ENABLE_PROMPTS,
        conversational_disable=config.CONVERSATIONAL_DISABLE_PROMPTS,
        voice_mode_enable=config.VOICE_MODE_ENABLE_PROMPTS,
        voice_mode_disable=config.VOICE_MODE_DISABLE_PROMPTS,
    )
    if router.lang != "es":
        return StaticPhraseSource(pools)
    return TimeBucketPhraseSource(
        pools,
        buckets=(
            TimeBucket(*config.PHRASE_MORNING_HOURS, config.PHRASE_MORNING_PROMPTS),
            TimeBucket(*config.PHRASE_AFTERNOON_HOURS, config.PHRASE_AFTERNOON_PROMPTS),
            TimeBucket(*config.PHRASE_EVENING_HOURS, config.PHRASE_EVENING_PROMPTS),
            TimeBucket(*config.PHRASE_NIGHT_HOURS, config.PHRASE_NIGHT_PROMPTS),
        ),
    )
