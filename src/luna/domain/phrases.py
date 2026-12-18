import enum
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

PhrasePool = tuple[str, ...]


class PhraseKind(enum.Enum):
    PROMPT = enum.auto()
    UNSURE = enum.auto()
    EXIT = enum.auto()
    CONVERSATIONAL_ENABLE = enum.auto()
    CONVERSATIONAL_DISABLE = enum.auto()
    VOICE_MODE_ENABLE = enum.auto()
    VOICE_MODE_DISABLE = enum.auto()


@dataclass(frozen=True)
class PhrasePools:
    default_prompts: PhrasePool
    unsure: PhrasePool
    exits: PhrasePool
    conversational_enable: PhrasePool
    conversational_disable: PhrasePool
    voice_mode_enable: PhrasePool = ("Modo voz total activado. Te escucho sin que pulses nada.",)
    voice_mode_disable: PhrasePool = ("Modo voz total desactivado. Vuelvo al pulsador.",)


@dataclass(frozen=True)
class TimeBucket:
    start_hour: int
    end_hour: int
    prompts: PhrasePool

    def contains(self, hour: int) -> bool:
        return self.start_hour <= hour < self.end_hour


class PhraseSource(Protocol):
    """Provides the spoken phrase pools used by the interaction loop."""

    def prompt_variants(self) -> PhrasePool:
        """Activation confirmations spoken right after the wake word."""
        ...

    def unsure_variants(self) -> PhrasePool:
        """Replies used when the utterance was not understood."""
        ...

    def exit_phrases(self) -> PhrasePool:
        """Farewells used when leaving the foreground mode."""
        ...

    def conversational_enable_variants(self) -> PhrasePool:
        """Confirmation spoken when enabling conversational mode."""
        ...

    def conversational_disable_variants(self) -> PhrasePool:
        """Confirmation spoken when disabling conversational mode."""
        ...

    def voice_mode_enable_variants(self) -> PhrasePool:
        """Confirmation spoken when enabling hands-free (total voice) mode."""
        ...

    def voice_mode_disable_variants(self) -> PhrasePool:
        """Confirmation spoken when disabling hands-free mode."""
        ...


class StaticPhraseSource:
    """Returns fixed pools regardless of time."""

    def __init__(self, pools: PhrasePools) -> None:
        self._pools = pools

    def prompt_variants(self) -> PhrasePool:
        return self._pools.default_prompts

    def unsure_variants(self) -> PhrasePool:
        return self._pools.unsure

    def exit_phrases(self) -> PhrasePool:
        return self._pools.exits

    def conversational_enable_variants(self) -> PhrasePool:
        return self._pools.conversational_enable

    def conversational_disable_variants(self) -> PhrasePool:
        return self._pools.conversational_disable

    def voice_mode_enable_variants(self) -> PhrasePool:
        return self._pools.voice_mode_enable

    def voice_mode_disable_variants(self) -> PhrasePool:
        return self._pools.voice_mode_disable


class TimeBucketPhraseSource(StaticPhraseSource):
    """Selects activation prompts from the time bucket matching the current hour.

    Hours not covered by any bucket (or covered by an empty bucket) fall back
    to the default pool.
    """

    def __init__(
        self,
        pools: PhrasePools,
        buckets: tuple[TimeBucket, ...] = (),
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        super().__init__(pools)
        self._buckets = buckets
        self._clock = clock or datetime.now

    def prompt_variants(self) -> PhrasePool:
        hour = self._clock().hour
        for bucket in self._buckets:
            if bucket.contains(hour):
                if bucket.prompts:
                    return bucket.prompts
                break
        return super().prompt_variants()
