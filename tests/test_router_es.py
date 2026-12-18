import unittest
from datetime import datetime

from luna.domain.router import Intent, Response, Router

FAKE_NOW = datetime(2026, 8, 19, 14, 5, 0)


class SpanishRouterTest(unittest.TestCase):

    def setUp(self) -> None:
        self.router = Router(clock=lambda: FAKE_NOW)

    def test_default_language_is_spanish(self) -> None:
        response = self.router.respond("hola")
        self.assertEqual(response.intent, Intent.GREETING)

    def test_greeting(self) -> None:
        response = self.router.respond("hola")
        self.assertIsInstance(response, Response)
        self.assertEqual(response.intent, Intent.GREETING)
        self.assertIn("¡Hola!", response.text)

    def test_greeting_with_punctuation(self) -> None:
        response = self.router.respond("¡Hola, Luna!")
        self.assertEqual(response.intent, Intent.GREETING)

    def test_time(self) -> None:
        response = self.router.respond("¿qué hora es?")
        self.assertEqual(response.intent, Intent.TIME)
        self.assertEqual(response.text, "Son las 14:05.")

    def test_date(self) -> None:
        response = self.router.respond("¿qué día es hoy?")
        self.assertEqual(response.intent, Intent.DATE)
        self.assertEqual(response.text, "Hoy es miércoles, 19 de agosto de 2026.")

    def test_date_keyword_fecha(self) -> None:
        response = self.router.respond("dime la fecha")
        self.assertEqual(response.intent, Intent.DATE)

    def test_echo(self) -> None:
        response = self.router.respond("esto es una prueba")
        self.assertEqual(response.intent, Intent.ECHO)
        self.assertIn("esto es una prueba", response.text)

    def test_fallback(self) -> None:
        response = self.router.respond("reproduce la pantera rosa")
        self.assertEqual(response.intent, Intent.FALLBACK)
        self.assertIn("No estoy seguro", response.text)

    def test_empty_input_falls_back(self) -> None:
        response = self.router.respond("   ")
        self.assertEqual(response.intent, Intent.FALLBACK)
        self.assertIn("No entendí eso", response.text)

    def test_time_uses_injected_clock(self) -> None:
        router = Router(clock=lambda: datetime(1970, 1, 1, 0, 0, 0))
        response = router.respond("hora")
        self.assertIn("00:00", response.text)

    def test_unsupported_language_raises(self) -> None:
        with self.assertRaises(ValueError):
            Router(lang="fr")

    def test_prompt_variants_exposed(self) -> None:
        self.assertIn("¿Dime?", self.router.prompt_variants)
        self.assertGreaterEqual(len(self.router.prompt_variants), 2)

    def test_unsure_variants_exposed(self) -> None:
        self.assertGreaterEqual(len(self.router.unsure_variants), 2)
        self.assertTrue(any("repetir" in v for v in self.router.unsure_variants))


if __name__ == "__main__":
    unittest.main()