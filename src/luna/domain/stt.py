from dataclasses import dataclass
from typing import Protocol

import numpy as np

@dataclass(frozen=True)
class Transcription:
    text: str
    confidence: float

class STT(Protocol):
    """Converts a captured audio buffer into text."""

    def transcribe(self, audio: np.ndarray) -> Transcription:
        """Transcribe mono float32 audio and return text with a confidence score."""
        ...