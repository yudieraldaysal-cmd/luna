import unittest

from luna.domain.matching import (
    fuzzy_equals,
    levenshtein,
    phonetic_key,
    phonetically_equivalent,
    transliterate,
)


class MatchingTest(unittest.TestCase):

    def test_levenshtein_zero(self) -> None:
        self.assertEqual(levenshtein("luna", "luna"), 0)

    def test_levenshtein_substitution(self) -> None:
        self.assertEqual(levenshtein("luna", "lula"), 1)

    def test_levenshtein_deletion(self) -> None:
        self.assertEqual(levenshtein("luna", "lurna"), 1)

    def test_fuzzy_exact(self) -> None:
        self.assertTrue(fuzzy_equals("luna", "luna"))

    def test_fuzzy_one_edit(self) -> None:
        self.assertTrue(fuzzy_equals("lula", "luna"))
        self.assertTrue(fuzzy_equals("lurna", "luna"))

    def test_fuzzy_rejects_far(self) -> None:
        self.assertFalse(fuzzy_equals("banana", "luna"))

    def test_phonetic_key_drops_vowels(self) -> None:
        self.assertEqual(phonetic_key("luna"), "ln")
        self.assertEqual(phonetic_key("lula"), "l")

    def test_phonetic_key_collapses(self) -> None:
        self.assertEqual(phonetic_key("moon"), "mn")
        self.assertEqual(phonetic_key("hello"), "hl")

    def test_phonetic_equivalent(self) -> None:
        self.assertTrue(phonetically_equivalent("luna", "luna"))
        self.assertTrue(phonetically_equivalent("luna", "lurn"))
        self.assertTrue(phonetically_equivalent("lunnah", "luna"))

    def test_phonetic_rejects_distinct(self) -> None:
        self.assertFalse(phonetically_equivalent("luna", "mobile"))

    def test_phonetic_rejects_function_words(self) -> None:
        self.assertFalse(phonetically_equivalent("on", "luna"))
        self.assertFalse(phonetically_equivalent("no", "luna"))
        self.assertFalse(phonetically_equivalent("in", "luna"))

    def test_phonetic_rejects_unrelated_skeleton(self) -> None:
        self.assertFalse(phonetically_equivalent("look", "luna"))
        self.assertFalse(phonetically_equivalent("come", "luna"))

    def test_transliterate_maps_word(self) -> None:
        self.assertEqual(transliterate("луна"), "luna")

    def test_transliterate_mixed_case(self) -> None:
        self.assertEqual(transliterate("Луна"), "luna")

    def test_transliterate_multi_char_mappings(self) -> None:
        self.assertEqual(transliterate("что"), "chto")
        self.assertEqual(transliterate("привет"), "privet")

    def test_transliterate_leaves_latin_and_combining_marks(self) -> None:
        self.assertEqual(transliterate("lúna"), "lu\u0301na")
        self.assertEqual(transliterate("hello"), "hello")


if __name__ == "__main__":
    unittest.main()