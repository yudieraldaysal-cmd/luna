import enum
from dataclasses import dataclass
from typing import Protocol

import numpy as np

class WakeWordType(enum.Enum):
    REMOVED = enum.auto()
    ACTIVATION_ONLY = enum.auto()
    ACTIVATION_WITH_INPUT = enum.auto()

@dataclass(frozen=True)
class VoiceInput:
    raw_audio: np.ndarray
    transcript: str
    wake_word_detected: bool
    remaining_text: str

@dataclass(frozen=True)
class WakeWordResult:
    type: WakeWordType
    remaining_text: str = ""

    @property
    def wake_word_detected(self) -> bool:
        return self.type is not WakeWordType.REMOVED

class WakeWordEngine(Protocol):
    """Classifies a transcript and strips the wake word from it."""

    def analyze(self, transcript: str, confidence: float = 0.0) -> WakeWordResult:
        """Return the classification and the command text left after the wake word."""
        ...