import unittest

import numpy as np

from luna.app.voice_loop import VoiceLoop
from luna.domain.conversation import ConversationHistory
from luna.domain.llm import Completion, Message
from luna.domain.phrases import PhrasePools, StaticPhraseSource
from luna.domain.router import Router
from luna.domain.stt import Transcription
from luna.domain.wake_word import WakeWordResult, WakeWordType


class _FakeVAD:
    def listen(self):
        return np.zeros(160)


class _FakeSTT:
    def transcribe(self, audio):
        return Transcription(text="", confidence=0.0)


class _FakeTTS:
    def __init__(self) -> None:
        self.spoken = []

    def speak(self, text: str) -> None:
        self.spoken.append(text)


class _Wake:
    def analyze(self, transcript, confidence=0.0):
        return WakeWordResult(WakeWordType.REMOVED)


class RecordingModel:
    def __init__(self) -> None:
        self.calls: list[tuple[Message, ...]] = []

    def complete(self, messages):
        self.calls.append(tuple(messages))
        return Completion("Respuesta conversacional.")


class BrokenModel:
    def complete(self, messages):
        raise RuntimeError("backend down")


def build_loop(model=None, history=None, **kwargs) -> VoiceLoop:
    return VoiceLoop(
        vad=kwargs.pop("vad", _FakeVAD()),
        stt=kwargs.pop("stt", _FakeSTT()),
        tts=kwargs.pop("tts"),
        wake_word=_Wake(),
        router=kwargs.pop("router", Router(lang="en")),
        executor=None,
        picker=lambda variants: variants[0],
        model=model,
        history=history,
        **kwargs,
    )


class ConversationalBranchTest(unittest.TestCase):

    def setUp(self) -> None:
        self.tts = _FakeTTS()
        self.model = RecordingModel()
        self.history = ConversationHistory(6)
        self.loop = build_loop(model=self.model, tts=self.tts, history=self.history)
        self.loop._conversational_mode = True

    def test_greeting_is_answered_by_model(self) -> None:
        self.loop._respond("hello there")
        self.assertEqual(self.tts.spoken, ["Respuesta conversacional."])
        self.assertNotIn("Hello! How can I help you?", self.tts.spoken)

    def test_fallback_is_answered_by_model(self) -> None:
        self.loop._respond("play the pink panther")
        self.assertEqual(self.tts.spoken, ["Respuesta conversacional."])

    def test_time_stays_deterministic_and_skips_model(self) -> None:
        self.loop._respond("what time is it")
        self.assertEqual(self.model.calls, [])
        self.assertTrue(any("time" in text.lower() for text in self.tts.spoken))

    def test_history_feeds_next_prompt(self) -> None:
        self.loop._respond("hola luna")
        self.loop._respond("otra cosa interesante")
        second_prompt = self.model.calls[1]
        roles = [m.role for m in second_prompt]
        self.assertIn("assistant", roles)
        self.assertEqual(second_prompt[-1].content, "otra cosa interesante")

    def test_no_history_object_keeps_single_turn_prompts(self) -> None:
        loop = build_loop(model=self.model, tts=self.tts, history=None)
        loop._conversational_mode = True
        loop._respond("hola")
        loop._respond("hola")
        self.assertEqual(len(self.model.calls[0]), len(self.model.calls[1]))


class DegradationTest(unittest.TestCase):

    def test_model_failure_falls_back_to_rule_reply(self) -> None:
        tts = _FakeTTS()
        loop = build_loop(model=BrokenModel(), tts=tts)
        loop._respond("play the pink panther")
        self.assertEqual(tts.spoken, ["I'm not sure how to help with that yet."])

    def test_without_model_behaviour_is_purely_rule_based(self) -> None:
        tts = _FakeTTS()
        loop = build_loop(tts=tts)
        loop._respond("hello")
        self.assertEqual(tts.spoken, ["Hello! How can I help you?"])


class PhraseSourceWiringTest(unittest.TestCase):

    def test_voice_mode_phrase_is_handled_by_the_shared_service(self) -> None:
        tts = _FakeTTS()
        loop = build_loop(tts=tts)
        loop._respond("Luna, modo voz total")
        self.assertTrue(loop._voice_mode)
        self.assertTrue(tts.spoken)
        loop._respond("desactivar modo voz total")
        self.assertFalse(loop._voice_mode)

    def test_custom_phrase_source_drives_activation_prompt(self) -> None:
        tts = _FakeTTS()
        source = StaticPhraseSource(
            PhrasePools(
                default_prompts=("Pool personalizado.",),
                unsure=("¿Puedes repetir?",),
                exits=("Hasta luego.",),
                conversational_enable=("Activado.",),
                conversational_disable=("Desactivado.",),
            )
        )
        class _CaptureVAD:
            def __init__(self) -> None:
                self.usages = 0

            def listen(self):
                self.usages += 1
                if self.usages == 1:
                    return np.ones(160)
                return np.zeros(160)

        class _STT:
            def __init__(self, texts) -> None:
                self.texts = list(texts)

            def transcribe(self, audio):
                return Transcription(text=self.texts.pop(0), confidence=0.9)

        class _SequenceWake:
            def __init__(self, results) -> None:
                self.results = list(results)

            def analyze(self, transcript, confidence=0.0):
                return self.results.pop(0)

        loop = build_loop(
            tts=tts,
            stt=_STT(["luna", "listo"]),
            vad=_CaptureVAD(),
            phrases=source,
        )
        loop._wake_word = _SequenceWake([
            WakeWordResult(WakeWordType.ACTIVATION_ONLY),
            WakeWordResult(WakeWordType.REMOVED),
        ])
        loop._wait_cycle()
        self.assertIn("Pool personalizado.", tts.spoken)


if __name__ == "__main__":
    unittest.main()
