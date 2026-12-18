import unicodedata

from luna import config
from luna.domain.matching import fuzzy_equals, phonetically_equivalent, transliterate
from luna.domain.normalizer import words
from luna.domain.wake_word import WakeWordEngine, WakeWordResult, WakeWordType


def _is_transliterable(text: str) -> bool:
    """True when every letter is Latin (with diacritics) or Cyrillic (mappable to Latin)."""
    for char in text:
        if char.isalpha() and not char.isascii():
            name = unicodedata.name(char, "")
            if not (name.startswith("CYRILLIC") or name.startswith("LATIN")):
                return False
    return True


class WhisperWakeWord(WakeWordEngine):
    """Classifies transcribed utterances against the wake word.

    Robustness pipeline: non-transliterable-script rejection → Cyrillic
    transliteration → anywhere exact/fuzzy/phonetic match → command is the text
    after the wake word → confidence gate applied only when a command would be
    routed.
    """

    def __init__(
        self,
        wake_word: str = config.WAKE_WORD,
        confidence_threshold: float = config.WAKE_CONFIDENCE_THRESHOLD,
    ) -> None:
        self._target = wake_word.lower()
        self._confidence_threshold = confidence_threshold

    def analyze(self, transcript: str, confidence: float = 0.0) -> WakeWordResult:
        if not transcript or not transcript.strip():
            return WakeWordResult(WakeWordType.REMOVED)
        if not _is_transliterable(transcript):
            return WakeWordResult(WakeWordType.REMOVED)

        raw_tokens = words(transcript)
        if not raw_tokens:
            return WakeWordResult(WakeWordType.REMOVED)

        latin_tokens = words(transliterate(transcript))
        matched_index = next(
            (index for index, token in enumerate(latin_tokens) if self._matches(token)),
            None,
        )

        if matched_index is None:
            return WakeWordResult(WakeWordType.REMOVED)

        remaining = " ".join(raw_tokens[matched_index + 1:]).strip()

        if not remaining:
            return WakeWordResult(WakeWordType.ACTIVATION_ONLY)
        if confidence < self._confidence_threshold:
            return WakeWordResult(WakeWordType.ACTIVATION_UNSURE, remaining_text=remaining)
        return WakeWordResult(WakeWordType.ACTIVATION_WITH_INPUT, remaining_text=remaining)

    def _matches(self, word: str) -> bool:
        return (
            word == self._target
            or fuzzy_equals(word, self._target, max_distance=1)
            or phonetically_equivalent(word, self._target)
        )