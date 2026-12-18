import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from luna.domain.actions import ActionId
from luna.domain.conversation import ConversationHistory
from luna.domain.llm import Completion
from luna.domain.router import Router
from luna.domain.stt import Transcription
from luna.service import LLMBackend, LunaService
from luna.tools.audit import AuditLog
from luna.tools.executor import LaunchResult


class _FakeExecutor:
    def __init__(self) -> None:
        self.requests = []

    def perform(self, request):
        self.requests.append(request)
        return LaunchResult(f"Ejecutado {request.action_id.value}.")


class _RecordingModel:
    def __init__(self, reply: str = "Hola, soy Luna.") -> None:
        self.reply = reply
        self.prompts = []

    def complete(self, messages):
        self.prompts.append(messages)
        return Completion(self.reply)


class _FakeSTT:
    def __init__(self, text: str) -> None:
        self.text = text

    def transcribe(self, audio):
        return Transcription(text=self.text, confidence=0.9)


class _ExplodingWake:
    def analyze(self, transcript, confidence=0.0):  # pragma: no cover - must not run
        raise AssertionError("wake word must be bypassed for control phrases")


class LunaServiceTest(unittest.TestCase):

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.audit_path = Path(self._tmp.name) / "audit.jsonl"
        self.executor = _FakeExecutor()
        self.service = LunaService(
            router=Router(lang="es"),
            executor=self.executor,
            audit=AuditLog(self.audit_path),
            picker=lambda variants: variants[0],
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_voice_mode_can_be_enabled_by_voice(self) -> None:
        result = self.service.handle_text("modo voz total")
        self.assertTrue(result.voice_mode)
        self.assertEqual(result.intent, "mode:voice_on")
        self.assertTrue(result.text)

    def test_voice_mode_can_be_disabled_by_voice(self) -> None:
        self.service.set_voice_mode(True)
        result = self.service.handle_text("desactivar modo voz total")
        self.assertFalse(result.voice_mode)
        self.assertEqual(result.intent, "mode:voice_off")

    def test_voice_mode_works_with_wake_word_prefix(self) -> None:
        result = self.service.handle_text("Luna, modo voz total")
        self.assertTrue(result.voice_mode)

    def test_voice_mode_is_reported_in_status(self) -> None:
        self.service.set_voice_mode(True)
        self.assertTrue(self.service.get_status().voice_mode)

    def test_conversational_model_reply_reaches_the_caller(self) -> None:
        model = _RecordingModel()
        service = LunaService(
            router=Router(lang="es"),
            executor=self.executor,
            model=model,
            history=ConversationHistory(4),
            audit=AuditLog(self.audit_path),
            picker=lambda variants: variants[0],
        )
        service.set_conversational(True)

        result = service.handle_text("hola")

        self.assertEqual(result.text, "Hola, soy Luna.")
        self.assertEqual(result.intent, "llm:greeting")
        self.assertIs(result.backend, LLMBackend.LOCAL)

    def test_model_failure_falls_back_to_rule_text(self) -> None:
        class _Broken:
            def complete(self, messages):
                raise RuntimeError("down")

        service = LunaService(
            router=Router(lang="es"),
            executor=self.executor,
            model=_Broken(),
            history=ConversationHistory(4),
            picker=lambda variants: variants[0],
        )
        service.set_conversational(True)
        result = service.handle_text("hola")
        self.assertIn("Hola", result.text)
        self.assertEqual(result.intent, "greeting")

    def test_forbidden_requests_never_reach_the_executor(self) -> None:
        result = self.service.handle_text("borra mi carpeta de proyectos")
        self.assertEqual(result.intent, "forbidden")
        self.assertEqual(self.executor.requests, [])

    def test_action_is_executed_and_audited(self) -> None:
        result = self.service.handle_text("abre el navegador")

        self.assertEqual(result.intent, "action:open_browser")
        self.assertEqual(
            [request.action_id for request in self.executor.requests], [ActionId.OPEN_BROWSER]
        )
        lines = self.audit_path.read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 1)
        entry = json.loads(lines[0])
        self.assertEqual(entry["tool"], "open_browser")
        self.assertEqual(entry["decision"], "allow")

    def test_personality_update_is_applied(self) -> None:
        self.service.update_personality_traits({"humor": "low", "sarcasm": "high"})
        traits = self.service.get_personality_traits()
        self.assertEqual(traits["humor"], "low")
        self.assertEqual(traits["sarcasm"], "high")

    def test_control_phrase_bypasses_the_wake_gate(self) -> None:
        service = LunaService(
            router=Router(lang="es"),
            executor=self.executor,
            stt=_FakeSTT("desactivar modo voz total"),
            audit=AuditLog(self.audit_path),
        )
        service._wake = _ExplodingWake()
        detected, text = service.check_wake(np.zeros(160, dtype=np.float32))
        self.assertTrue(detected)
        self.assertEqual(text, "desactivar modo voz total")


class ServiceInteractionModeTest(unittest.TestCase):

    def test_mode_is_a_string_enum_for_the_api(self) -> None:
        service = LunaService(
            router=Router(lang="es"),
            executor=_FakeExecutor(),
            audit=AuditLog(Path(tempfile.gettempdir()) / "luna-test-audit.jsonl"),
        )
        self.assertEqual(service.get_status().mode.value, "background")


if __name__ == "__main__":
    unittest.main()
