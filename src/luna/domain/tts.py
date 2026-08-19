from typing import Protocol

import numpy as np

class TTS(Protocol):
    """Converts text into speech and plays it aloud."""

    def synthesize(self, text: str) -> tuple[np.ndarray, int]:
        """Return (mono float32 audio, sample_rate) for the given text."""
        ...

    def speak(self, text: str) -> None:
        """Synthesize the text and play it through the default output device."""
        ...