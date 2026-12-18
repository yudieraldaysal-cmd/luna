import unittest

from luna.domain.conversation import ConversationHistory
from luna.domain.llm import Completion, Message
from luna.domain.prompt import PromptBuilder


class FakeModel:
    def __init__(self, reply: str = "respuesta") -> None:
        self.reply = reply
        self.calls: list[tuple[Message, ...]] = []

    def complete(self, messages: tuple[Message, ...]) -> Completion:
        self.calls.append(messages)
        return Completion(self.reply)


class ConversationHistoryTest(unittest.TestCase):

    def test_empty_history_renders_no_messages(self) -> None:
        history = ConversationHistory(3)
        self.assertEqual(history.as_messages(), ())
        self.assertEqual(len(history), 0)

    def test_add_keeps_user_then_assistant_order(self) -> None:
        history = ConversationHistory(3)
        history.add("hola", "¡Hola!")
        messages = history.as_messages()
        self.assertEqual(
            [m.role for m in messages], ["user", "assistant"]
        )
        self.assertEqual(messages[0].content, "hola")
        self.assertEqual(messages[1].content, "¡Hola!")

    def test_history_is_bounded_to_last_exchanges(self) -> None:
        history = ConversationHistory(2)
        history.add("uno", "r1")
        history.add("dos", "r2")
        history.add("tres", "r3")
        self.assertEqual(len(history), 2)
        first_user = history.as_messages()[0]
        self.assertEqual(first_user.content, "dos")

    def test_blank_turns_are_ignored(self) -> None:
        history = ConversationHistory(3)
        history.add("", "")
        history.add("  ", "x")
        history.add("x", "   ")
        self.assertEqual(len(history), 0)

    def test_invalid_capacity_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ConversationHistory(0)


class PromptBuilderTest(unittest.TestCase):

    def setUp(self) -> None:
        self.builder = PromptBuilder()

    def test_build_without_history_has_system_and_user_only(self) -> None:
        messages = self.builder.build("cuéntame algo")
        self.assertEqual([m.role for m in messages], ["system", "user"])
        self.assertIn("Luna", messages[0].content)
        self.assertEqual(messages[1].content, "cuéntame algo")

    def test_build_with_history_inserts_exchanges_between(self) -> None:
        history = ConversationHistory(4)
        history.add("hola", "¡Hola! ¿Qué tal?")
        messages = self.builder.build("otra pregunta", history)
        self.assertEqual(
            [m.role for m in messages],
            ["system", "user", "assistant", "user"],
        )
        self.assertEqual(messages[-1].content, "otra pregunta")

    def test_custom_identity_is_used(self) -> None:
        builder = PromptBuilder(identity="Identidad de prueba")
        messages = builder.build("hi")
        self.assertTrue(messages[0].content.startswith("Identidad de prueba"))


class FakeModelContractTest(unittest.TestCase):

    def test_model_receives_prompt_messages(self) -> None:
        model = FakeModel(reply="ok")
        builder = PromptBuilder()
        messages = builder.build("¿qué tal?", None)
        completion = model.complete(messages)
        self.assertEqual(completion.text, "ok")
        self.assertEqual(model.calls[0][-1].content, "¿qué tal?")


if __name__ == "__main__":
    unittest.main()
