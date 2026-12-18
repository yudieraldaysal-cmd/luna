import unittest

import numpy as np

from luna.app.voice_loop import VoiceLoop
from luna.domain.interaction_mode import InteractionMode
from luna.domain.router import Router
from luna.domain.stt import Transcription
from luna.domain.wake_word import (
    VoiceInput,
    WakeWordResult,
    WakeWordType,
    is_exit_command,
)


class _FakeVAD:
    def __init__(self, audio=None) -> None:
        self.audio = np.zeros(160) if audio is None else audio

    def listen(self):
        return self.audio


class _FakeSTT:
    def __init__(self, texts) -> None:
        self.texts = list(texts)

    def transcribe(self, audio):
        return Transcription(text=self.texts.pop(0), confidence=0.0)


class _FakeTTS:
    def __init__(self) -> None:
        self.spoken = []

    def speak(self, text: str) -> None:
        self.spoken.append(text)


class _Wake:
    def __init__(self, results) -> None:
        self.results = list(results)

    def analyze(self, transcript, confidence=0.0):
        return self.results.pop(0)


def _make_loop(stt_texts, wake_results, picker=lambda v: v[0], audio=None):
    tts = _FakeTTS()
    loop = VoiceLoop(
        vad=_FakeVAD(audio),
        stt=_FakeSTT(stt_texts),
        tts=tts,
        wake_word=_Wake(wake_results),
        router=Router(lang="en"),
        executor=None,
        picker=picker,
    )
    return loop, tts


def _run_background(loop):
    while loop._mode is InteractionMode.BACKGROUND and loop._stt.texts:
        loop._wait_cycle()


class IsExitCommandTest(unittest.TestCase):

    def test_is_exit_command_exact(self):
        exit_words = ("descansa",)
        self.assertTrue(is_exit_command("descansa", exit_words))
        self.assertTrue(is_exit_command("DESCANSA", exit_words))
        self.assertTrue(is_exit_command("  descansa  ", exit_words))
        self.assertFalse(is_exit_command("hola", exit_words))

    def test_is_exit_command_with_punctuation(self):
        exit_words = ("descansa",)
        self.assertTrue(is_exit_command("descansa!", exit_words))
        self.assertTrue(is_exit_command("descansa.", exit_words))

    def test_is_exit_command_multi_word(self):
        exit_words = ("descansa", "luna descansa")
        self.assertTrue(is_exit_command("luna descansa", exit_words))
        self.assertTrue(is_exit_command("LUNA DESCANSA!", exit_words))

    def test_is_exit_command_empty(self):
        exit_words = ("descansa",)
        self.assertFalse(is_exit_command("", exit_words))
        self.assertFalse(is_exit_command(" ", exit_words))


class ModeTransitionTest(unittest.TestCase):

    def test_startup_mode_is_background(self):
        loop, _ = _make_loop([], [])
        self.assertIs(loop._mode, InteractionMode.BACKGROUND)

    def test_activation_with_input_enters_foreground(self):
        loop, tts = _make_loop(
            ["luna what time"],
            [WakeWordResult(WakeWordType.ACTIVATION_WITH_INPUT, remaining_text="what time")],
        )
        loop._wait_cycle()
        self.assertEqual(loop._mode, InteractionMode.FOREGROUND)
        self.assertTrue(any("time" in t for t in tts.spoken))

    def test_bare_activation_single_turn_then_foreground(self):
        loop, tts = _make_loop(
            ["luna", "what time"],
            [
                WakeWordResult(WakeWordType.ACTIVATION_ONLY),
                WakeWordResult(WakeWordType.REMOVED),
            ],
        )
        loop._wait_cycle()
        self.assertEqual(loop._mode, InteractionMode.FOREGROUND)
        self.assertEqual(tts.spoken[0], "Yes?")
        self.assertTrue(any("time" in t for t in tts.spoken))

    def test_unsure_never_enters_foreground(self):
        loop, tts = _make_loop(
            ["luna something", "what time"],
            [
                WakeWordResult(WakeWordType.ACTIVATION_UNSURE, remaining_text="something"),
                WakeWordResult(WakeWordType.REMOVED),
            ],
        )
        loop._wait_cycle()
        self.assertIs(loop._mode, InteractionMode.BACKGROUND)
        self.assertTrue(any("catch" in t for t in tts.spoken))
        self.assertTrue(any("time" in t for t in tts.spoken))


class ForegroundCycleTest(unittest.TestCase):

    def _foreground(self, stt_texts, wake_results, picker=lambda v: v[0]):
        loop, tts = _make_loop(stt_texts, wake_results, picker)
        loop._mode = InteractionMode.FOREGROUND
        return loop, tts

    def test_command_without_wake_word_keeps_foreground(self):
        loop, tts = self._foreground(
            ["what time"],
            [WakeWordResult(WakeWordType.REMOVED)],
        )
        loop._foreground_cycle()
        self.assertEqual(loop._mode, InteractionMode.FOREGROUND)
        self.assertTrue(any("time" in t for t in tts.spoken))

    def test_wake_word_stripped_in_foreground(self):
        loop, tts = self._foreground(
            ["luna what time"],
            [WakeWordResult(WakeWordType.ACTIVATION_WITH_INPUT, remaining_text="what time")],
        )
        loop._foreground_cycle()
        self.assertEqual(loop._mode, InteractionMode.FOREGROUND)
        self.assertTrue(any("time" in t for t in tts.spoken))

    def test_descansa_exits_to_background(self):
        loop, tts = self._foreground(
            ["descansa"],
            [WakeWordResult(WakeWordType.REMOVED)],
            picker=lambda v: v[0],
        )
        loop._foreground_cycle()
        self.assertIs(loop._mode, InteractionMode.BACKGROUND)
        self.assertEqual(tts.spoken[-1], "Claro, te espero.")

    def test_luna_descansa_reduces_to_exit(self):
        loop, tts = self._foreground(
            ["luna descansa"],
            [WakeWordResult(WakeWordType.ACTIVATION_WITH_INPUT, remaining_text="descansa")],
            picker=lambda v: v[-1],
        )
        loop._foreground_cycle()
        self.assertIs(loop._mode, InteractionMode.BACKGROUND)
        self.assertEqual(tts.spoken[-1], "De acuerdo, hasta luego.")

    def test_bare_luna_in_foreground_prompts_and_stays(self):
        loop, tts = self._foreground(
            ["luna"],
            [WakeWordResult(WakeWordType.ACTIVATION_ONLY)],
        )
        loop._foreground_cycle()
        self.assertEqual(loop._mode, InteractionMode.FOREGROUND)
        self.assertEqual(tts.spoken[0], "Yes?")

    def test_silence_in_foreground_stays(self):
        loop, tts = self._foreground(
            [""],
            [WakeWordResult(WakeWordType.REMOVED)],
        )
        loop._foreground_cycle()
        self.assertEqual(loop._mode, InteractionMode.FOREGROUND)
        self.assertEqual(tts.spoken, [])


class EmptyAudioTest(unittest.TestCase):

    def test_capture_returns_tuple_on_empty_audio(self):
        loop, tts = _make_loop([], [], audio=np.zeros(0))
        voice_input, result = loop._capture()
        self.assertIsInstance(voice_input, VoiceInput)
        self.assertEqual(result.type, WakeWordType.REMOVED)
        self.assertEqual(voice_input.transcript, "")
        self.assertFalse(result.wake_word_detected)

    def test_empty_audio_in_foreground_stays_without_speaking(self):
        loop, tts = _make_loop([], [], audio=np.zeros(0))
        loop._mode = InteractionMode.FOREGROUND
        loop._foreground_cycle()
        self.assertEqual(loop._mode, InteractionMode.FOREGROUND)
        self.assertEqual(tts.spoken, [])

    def test_empty_audio_in_background_stays_without_speaking(self):
        loop, tts = _make_loop([], [], audio=np.zeros(0))
        loop._wait_cycle()
        self.assertIs(loop._mode, InteractionMode.BACKGROUND)
        self.assertEqual(tts.spoken, [])


if __name__ == "__main__":
    unittest.main()
