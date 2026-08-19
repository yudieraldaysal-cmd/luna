import unittest

from luna.domain.normalizer import normalize, words


class NormalizerTest(unittest.TestCase):

    def test_lowercase(self) -> None:
        self.assertEqual(normalize("LUNA"), "luna")

    def test_strips_punctuation(self) -> None:
        self.assertEqual(normalize("Hola Luna, ¿cómo estás?"), "hola luna cómo estás")

    def test_collapses_whitespace(self) -> None:
        self.assertEqual(normalize("  luna   what   time "), "luna what time")

    def test_empty_and_blank(self) -> None:
        self.assertEqual(normalize(""), "")
        self.assertEqual(normalize("   "), "")

    def test_words(self) -> None:
        self.assertEqual(words("Luna, what time is it?"), ["luna", "what", "time", "is", "it"])


if __name__ == "__main__":
    unittest.main()