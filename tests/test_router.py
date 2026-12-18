import unittest
from datetime import datetime

from luna.domain.router import Intent, Response, Router

FAKE_NOW = datetime(2026, 8, 19, 14, 5, 0)


class RouterTest(unittest.TestCase):

    def setUp(self) -> None:
        self.router = Router(clock=lambda: FAKE_NOW, lang="en")

    def test_greeting(self) -> None:
        response = self.router.respond("hello")
        self.assertIsInstance(response, Response)
        self.assertEqual(response.intent, Intent.GREETING)
        self.assertIn("Hello", response.text)

    def test_greeting_with_punctuation(self) -> None:
        response = self.router.respond("Hello, Luna!")
        self.assertEqual(response.intent, Intent.GREETING)

    def test_time(self) -> None:
        response = self.router.respond("what time is it")
        self.assertEqual(response.intent, Intent.TIME)
        self.assertIn("2:05 PM", response.text)

    def test_date(self) -> None:
        response = self.router.respond("What's the date?")
        self.assertEqual(response.intent, Intent.DATE)
        self.assertIn("Wednesday, August 19, 2026", response.text)

    def test_echo(self) -> None:
        response = self.router.respond("this is a test")
        self.assertEqual(response.intent, Intent.ECHO)
        self.assertIn("this is a test", response.text)

    def test_fallback(self) -> None:
        response = self.router.respond("play the pink panther")
        self.assertEqual(response.intent, Intent.FALLBACK)
        self.assertIn("not sure", response.text)

    def test_empty_input_falls_back(self) -> None:
        response = self.router.respond("   ")
        self.assertEqual(response.intent, Intent.FALLBACK)

    def test_time_uses_injected_clock(self) -> None:
        router = Router(clock=lambda: datetime(1970, 1, 1, 0, 0, 0), lang="en")
        response = router.respond("time")
        self.assertIn("12:00 AM", response.text)


if __name__ == "__main__":
    unittest.main()