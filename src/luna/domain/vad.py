from typing import Protocol

import numpy as np

class VAD(Protocol):
    """Detects and captures a spoken utterance as mono float32 audio."""

    def listen(self) -> np.ndarray:
        """Block until one utterance has been captured and return the audio."""
        ...