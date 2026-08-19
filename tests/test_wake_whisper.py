import unittest

from luna.domain.wake_word import WakeWordType
from luna.voice.wake_whisper import WhisperWakeWord


class WhisperWakeWordTest(unittest.TestCase):

    def setUp(self) -> None:
        self.engine = WhisperWakeWord(confidence_threshold=-10.0)

    def test_bare_activation(self) -> None:
        result = self.engine.analyze("Luna, how are you?")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_WITH_INPUT)
        self.assertEqual(result.remaining_text, "how are you")

    def test_chained_command(self) -> None:
        result = self.engine.analyze("luna what time is it")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_WITH_INPUT)
        self.assertEqual(result.remaining_text, "what time is it")

    def test_wake_at_end_of_phrase(self) -> None:
        result = self.engine.analyze("Hello Luna")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_WITH_INPUT)
        self.assertEqual(result.remaining_text, "hello")

    def test_bare_wake_word_only(self) -> None:
        result = self.engine.analyze("luna")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_ONLY)
        self.assertEqual(result.remaining_text, "")

    def test_no_wake_word(self) -> None:
        result = self.engine.analyze("what time is it")
        self.assertEqual(result.type, WakeWordType.REMOVED)

    def test_non_latin_rejected(self) -> None:
        result = self.engine.analyze("луна привет")
        self.assertEqual(result.type, WakeWordType.REMOVED)

    def test_mid_sentence_rejected(self) -> None:
        result = self.engine.analyze("the luna is beautiful")
        self.assertEqual(result.type, WakeWordType.REMOVED)

    def test_phonetic_near_match(self) -> None:
        self.assertEqual(self.engine.analyze("lula").type, WakeWordType.ACTIVATION_ONLY)
        self.assertEqual(self.engine.analyze("lurna").type, WakeWordType.ACTIVATION_ONLY)

    def test_fuzzy_wake_with_input(self) -> None:
        result = self.engine.analyze("lula what time")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_WITH_INPUT)
        self.assertEqual(result.remaining_text, "what time")

    def test_low_confidence_suppressed(self) -> None:
        engine = WhisperWakeWord(confidence_threshold=-0.5)
        result = engine.analyze("luna", confidence=-1.2)
        self.assertEqual(result.type, WakeWordType.REMOVED)


if __name__ == "__main__":
    unittest.main()