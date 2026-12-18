import unittest
from unittest import mock

import numpy as np

from luna.app.voice_loop import VoiceLoop
from luna.domain.router import Router
from luna.domain.stt import Transcription
from luna.domain.wake_word import WakeWordResult, WakeWordType


class _FakeVAD:
    def __init__(self) -> None:
        self.audio = np.zeros(160)
        self.usages = 0

    def listen(self):
        self.usages += 1
        if self.usages == 1:
            return self.audio
        return np.zeros(160)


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


class VoiceLoopUnsureTest(unittest.TestCase):

    def test_low_confidence_command_prompts_repeat_then_routes(self) -> None:
        tts = _FakeTTS()
        wake = _Wake([
            WakeWordResult(WakeWordType.ACTIVATION_UNSURE, remaining_text="what time"),
            WakeWordResult(WakeWordType.REMOVED),
        ])
        loop = VoiceLoop(
            vad=_FakeVAD(),
            stt=_FakeSTT(["luna what time", "what time"]),
            tts=tts,
            wake_word=wake,
            router=Router(lang="en"),
            executor=None,
            picker=lambda variants: variants[0],
        )
        loop._wait_cycle()
        self.assertTrue(any("catch" in text or "didn't" in text for text in tts.spoken))
        self.assertTrue(any("time" in text for text in tts.spoken))

    def test_varied_picker_used(self) -> None:
        tts = _FakeTTS()
        wake = _Wake([
            WakeWordResult(WakeWordType.ACTIVATION_ONLY),
            WakeWordResult(WakeWordType.REMOVED),
        ])
        loop = VoiceLoop(
            vad=_FakeVAD(),
            stt=_FakeSTT(["luna", "hi"]),
            tts=tts,
            wake_word=wake,
            router=Router(lang="en"),
            executor=None,
            picker=lambda variants: variants[1],
        )
        loop._wait_cycle()
        self.assertEqual(tts.spoken[0], "Yes? What do you need?")


if __name__ == "__main__":
    unittest.main()
