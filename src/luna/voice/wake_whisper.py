from luna import config
from luna.domain.matching import fuzzy_equals, phonetically_equivalent
from luna.domain.normalizer import words
from luna.domain.wake_word import WakeWordEngine, WakeWordResult, WakeWordType


class WhisperWakeWord(WakeWordEngine):
    """Classifies transcribed utterances against the wake word.

    Robustness pipeline: confidence gate → non-Latin rejection →
    position-aware exact/fuzzy/phonetic match.
    """

    def __init__(
        self,
        wake_word: str = config.WAKE_WORD,
        confidence_threshold: float = config.WAKE_CONFIDENCE_THRESHOLD,
    ) -> None:
        self._target = wake_word.lower()
        self._confidence_threshold = confidence_threshold

    def analyze(self, transcript: str, confidence: float = 0.0) -> WakeWordResult:
        if confidence < self._confidence_threshold:
            return WakeWordResult(WakeWordType.REMOVED)
        if not transcript or not transcript.strip():
            return WakeWordResult(WakeWordType.REMOVED)
        if any(char.isalpha() and not char.isascii() for char in transcript):
            return WakeWordResult(WakeWordType.REMOVED)

        tokens = words(transcript)
        if not tokens:
            return WakeWordResult(WakeWordType.REMOVED)

        last_index = len(tokens) - 1
        matched_index: int | None = None
        if self._matches(tokens[0]):
            matched_index = 0
        elif self._matches(tokens[last_index]):
            matched_index = last_index

        if matched_index is None:
            return WakeWordResult(WakeWordType.REMOVED)

        remaining = " ".join(
            token for index, token in enumerate(tokens) if index != matched_index
        ).strip()

        if not remaining:
            return WakeWordResult(WakeWordType.ACTIVATION_ONLY)
        return WakeWordResult(WakeWordType.ACTIVATION_WITH_INPUT, remaining_text=remaining)

    def _matches(self, word: str) -> bool:
        return (
            word == self._target
            or fuzzy_equals(word, self._target, max_distance=1)
            or phonetically_equivalent(word, self._target)
        )