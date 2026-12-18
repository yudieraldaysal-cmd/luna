import unittest

from luna.domain.control import ControlCommand, detect_control, is_control_phrase


class DetectControlTest(unittest.TestCase):

    def test_voice_mode_on_phrases(self) -> None:
        for text in (
            "modo voz total",
            "Modo voz total.",
            "luna, modo voz total",
            "activar modo voz total",
            "modo de voz total",
            "modo manos libres",
        ):
            self.assertIs(detect_control(text), ControlCommand.VOICE_MODE_ON, text)

    def test_voice_mode_off_phrases(self) -> None:
        for text in (
            "desactivar modo voz total",
            "desactivar el modo voz total",
            "desactiva la voz total",
            "modo voz normal",
            "modo de voz normal",
            "salir de modo voz total",
        ):
            self.assertIs(detect_control(text), ControlCommand.VOICE_MODE_OFF, text)

    def test_conversational_phrases(self) -> None:
        self.assertIs(detect_control("modo charla"), ControlCommand.CONVERSATIONAL_ON)
        self.assertIs(detect_control("modo normal"), ControlCommand.CONVERSATIONAL_OFF)

    def test_regular_sentences_are_not_control(self) -> None:
        self.assertIsNone(detect_control("abre el navegador"))
        self.assertIsNone(detect_control("quiero hablar de mi modo de trabajo"))
        self.assertIsNone(detect_control(""))

    def test_control_phrase_helper(self) -> None:
        self.assertTrue(is_control_phrase("modo voz total"))
        self.assertFalse(is_control_phrase("qué hora es"))


if __name__ == "__main__":
    unittest.main()
