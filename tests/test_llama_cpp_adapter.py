import unittest

from luna.llm.llama_cpp_model import LlamaCppModel, strip_reasoning
from luna.domain.llm import Message


class StripReasoningTest(unittest.TestCase):

    def test_removes_complete_block(self) -> None:
        self.assertEqual(
            strip_reasoning("<think>razono</think>La respuesta es 4."),
            "La respuesta es 4.",
        )

    def test_removes_unterminated_tail(self) -> None:
        self.assertEqual(
            strip_reasoning("<think>razono sin cerrar"),
            "",
        )

    def test_plain_text_untouched(self) -> None:
        self.assertEqual(strip_reasoning("Hola."), "Hola.")

    def test_multiline_trace(self) -> None:
        text = "<think>línea1\nlínea2</think>\n\nRespuesta."
        self.assertEqual(strip_reasoning(text), "Respuesta.")


class FakeBackend:
    def __init__(self, content: str, supports_template_kwargs: bool = True) -> None:
        self.content = content
        self.supports = supports_template_kwargs
        self.calls: list[dict] = []

    def create_chat_completion(self, **kwargs):
        self.calls.append(kwargs)
        if "chat_template_kwargs" in kwargs and not self.supports:
            raise TypeError("unexpected keyword argument")
        return {
            "choices": [
                {
                    "message": {"content": self.content},
                    "finish_reason": "stop",
                }
            ]
        }


class LlamaCppModelCompleteTest(unittest.TestCase):

    def test_returns_completion_and_disables_thinking(self) -> None:
        backend = FakeBackend("<think>x</think>Hola, ¿qué tal?")
        model = LlamaCppModel(backend)
        completion = model.complete((Message("user", "hola"),))
        self.assertEqual(completion.text, "Hola, ¿qué tal?")
        self.assertEqual(completion.finish_reason, "stop")
        self.assertEqual(
            backend.calls[0]["chat_template_kwargs"], {"enable_thinking": False}
        )

    def test_retries_without_template_kwargs_on_type_error(self) -> None:
        backend = FakeBackend("respuesta", supports_template_kwargs=False)
        model = LlamaCppModel(backend)
        completion = model.complete((Message("user", "hola"),))
        self.assertEqual(completion.text, "respuesta")
        self.assertNotIn(
            "chat_template_kwargs", backend.calls[-1]
        )

    def test_empty_reply_raises_for_degradation(self) -> None:
        backend = FakeBackend("<think>solo razonamiento</think>")
        model = LlamaCppModel(backend)
        with self.assertRaises(RuntimeError):
            model.complete((Message("user", "hola"),))

    def test_system_message_carries_no_think_soft_switch(self) -> None:
        backend = FakeBackend("ok")
        model = LlamaCppModel(backend)
        model.complete(
            (
                Message("system", "Eres Luna."),
                Message("user", "hola"),
            )
        )
        sent = backend.calls[-1]["messages"]
        self.assertTrue(sent[0]["content"].endswith("/no_think"))
        self.assertEqual(sent[1]["content"], "hola")


if __name__ == "__main__":
    unittest.main()
