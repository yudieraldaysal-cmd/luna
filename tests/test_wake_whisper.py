import unittest

import numpy as np

from luna.domain.wake_word import WakeWordType
from luna.voice.kokoro_tts import _pad_tail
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

    def test_wake_at_end_of_phrase_is_bare_activation(self) -> None:
        result = self.engine.analyze("Hello Luna")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_ONLY)
        self.assertEqual(result.remaining_text, "")

    def test_bare_wake_word_only(self) -> None:
        result = self.engine.analyze("luna")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_ONLY)
        self.assertEqual(result.remaining_text, "")

    def test_no_wake_word(self) -> None:
        result = self.engine.analyze("what time is it")
        self.assertEqual(result.type, WakeWordType.REMOVED)

    def test_cyrillic_bare_activation(self) -> None:
        result = self.engine.analyze("луна")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_ONLY)

    def test_cyrillic_with_command(self) -> None:
        result = self.engine.analyze("Луна, что время?")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_WITH_INPUT)
        self.assertEqual(result.remaining_text, "что время")

    def test_cyrillic_with_combining_accent(self) -> None:
        result = self.engine.analyze("лу́на привет")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_WITH_INPUT)
        self.assertEqual(result.remaining_text, "привет")

    def test_cyrillic_capitalized(self) -> None:
        result = self.engine.analyze("Луна привет")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_WITH_INPUT)
        self.assertEqual(result.remaining_text, "привет")

    def test_punctuation_variants(self) -> None:
        self.assertEqual(self.engine.analyze("Luna!").type, WakeWordType.ACTIVATION_ONLY)
        self.assertEqual(self.engine.analyze("¡Luna!").type, WakeWordType.ACTIVATION_ONLY)
        self.assertEqual(self.engine.analyze("LUNA.").type, WakeWordType.ACTIVATION_ONLY)

    def test_non_transliterable_rejected(self) -> None:
        self.assertEqual(self.engine.analyze("こんにちは").type, WakeWordType.REMOVED)
        self.assertEqual(self.engine.analyze("مرحبا").type, WakeWordType.REMOVED)
        self.assertEqual(self.engine.analyze("안녕하세요").type, WakeWordType.REMOVED)

    def test_spanish_accented_command(self) -> None:
        result = self.engine.analyze("luna ¿qué hora es?")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_WITH_INPUT)
        self.assertEqual(result.remaining_text, "qué hora es")

    def test_mid_sentence_bare_mention_activates(self) -> None:
        result = self.engine.analyze("just thinking of luna")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_ONLY)
        self.assertEqual(result.remaining_text, "")

    def test_wake_anywhere_routes_command_after(self) -> None:
        result = self.engine.analyze("Arawi, look, come on, Arawi, Luna, why time is it?")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_WITH_INPUT)
        self.assertEqual(result.remaining_text, "why time is it")

    def test_wake_mid_sentence_ignores_leading_text(self) -> None:
        result = self.engine.analyze("hey arawi, luna what time is it")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_WITH_INPUT)
        self.assertEqual(result.remaining_text, "what time is it")

    def test_phonetic_near_match(self) -> None:
        self.assertEqual(self.engine.analyze("lula").type, WakeWordType.ACTIVATION_ONLY)
        self.assertEqual(self.engine.analyze("lurna").type, WakeWordType.ACTIVATION_ONLY)

    def test_fuzzy_wake_with_input(self) -> None:
        result = self.engine.analyze("lula what time")
        self.assertEqual(result.type, WakeWordType.ACTIVATION_WITH_INPUT)
        self.assertEqual(result.remaining_text, "what time")

    def test_low_confidence_bare_wake_still_activates(self) -> None:
        engine = WhisperWakeWord(confidence_threshold=-0.5)
        result = engine.analyze("luna", confidence=-1.2)
        self.assertEqual(result.type, WakeWordType.ACTIVATION_ONLY)

    def test_low_confidence_command_unsure_not_routed(self) -> None:
        engine = WhisperWakeWord(confidence_threshold=-0.5)
        result = engine.analyze("luna what time", confidence=-1.2)
        self.assertEqual(result.type, WakeWordType.ACTIVATION_UNSURE)
        self.assertEqual(result.remaining_text, "what time")

    def test_low_confidence_spanish_command_unsure(self) -> None:
        engine = WhisperWakeWord()
        result = engine.analyze("Luna, abre la capeta música", confidence=-0.8)
        self.assertEqual(result.type, WakeWordType.ACTIVATION_UNSURE)
        self.assertTrue(result.wake_word_detected)
        self.assertEqual(result.remaining_text, "abre la capeta música")

    def test_high_confidence_spanish_command_routed(self) -> None:
        engine = WhisperWakeWord()
        result = engine.analyze("Luna, abre la capeta música", confidence=0.0)
        self.assertEqual(result.type, WakeWordType.ACTIVATION_WITH_INPUT)
        self.assertEqual(result.remaining_text, "abre la capeta música")

    def test_high_confidence_command_routed(self) -> None:
        engine = WhisperWakeWord(confidence_threshold=-0.5)
        result = engine.analyze("luna what time", confidence=-0.05)
        self.assertEqual(result.type, WakeWordType.ACTIVATION_WITH_INPUT)
        self.assertEqual(result.remaining_text, "what time")


class KokoroTailPadTest(unittest.TestCase):

    def test_pad_appends_silence(self) -> None:
        audio = np.ones(1000, dtype=np.float32)
        padded = _pad_tail(audio, sample_rate=1000, pad_ms=200)
        self.assertEqual(len(padded), 1200)
        self.assertTrue(np.all(padded[:1000] == 1.0))
        self.assertTrue(np.all(padded[1000:] == 0.0))

    def test_zero_pad_returns_unchanged_length(self) -> None:
        audio = np.ones(1000, dtype=np.float32)
        self.assertEqual(len(_pad_tail(audio, 1000, pad_ms=0)), 1000)

    def test_default_pad_ms_uses_config(self) -> None:
        audio = np.ones(0, dtype=np.float32)
        padded = _pad_tail(audio, sample_rate=1000)
        self.assertEqual(len(padded), 200)


if __name__ == "__main__":
    unittest.main()