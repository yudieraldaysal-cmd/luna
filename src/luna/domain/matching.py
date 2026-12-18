_VOWELS = frozenset("aeiouy")

_CYRILLIC_TO_LATIN = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}


def transliterate(text: str) -> str:
    """Best-effort Cyrillic-to-Latin transliteration; other characters pass through."""
    return "".join(_CYRILLIC_TO_LATIN.get(char.lower(), char) for char in text)


def levenshtein(a: str, b: str) -> int:
    """Damerau-free classic edit distance between two strings."""
    if len(a) < len(b):
        a, b = b, a
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j - 1] + cost))
        previous = current
    return previous[-1]


def fuzzy_equals(word: str, target: str, max_distance: int = 1) -> bool:
    """True when the word is within max_distance edits of the target."""
    if abs(len(word) - len(target)) > max_distance:
        return False
    return levenshtein(word, target) <= max_distance


def phonetic_key(word: str) -> str:
    """Consonant skeleton: drop vowels, collapse consecutive identical consonants."""
    skeleton: list[str] = []
    for ch in word.lower():
        if ch.isalpha() and ch not in _VOWELS:
            if skeleton and skeleton[-1] == ch:
                continue
            skeleton.append(ch)
    return "".join(skeleton)


def _is_subsequence(shorter: str, longer: str) -> bool:
    it = iter(longer)
    return all(char in it for char in shorter)


def phonetically_equivalent(a: str, b: str) -> bool:
    """True when one consonant skeleton is contained in the other with few insertions.

    Accepts near-matches where extra consonants are inserted into the target
    skeleton ("lurn" -> "lrn" contains "ln"; "lunnah" -> "lnh" contains "ln"),
    but rejects unrelated skeletons ("on" -> "n", "look" -> "lk" do not contain
    "ln" in order).
    """
    ka = phonetic_key(a)
    kb = phonetic_key(b)
    if not ka or not kb:
        return False
    if ka == kb:
        return True
    if len(ka) > len(kb):
        ka, kb = kb, ka
    if len(kb) - len(ka) > 2 or len(ka) < 2:
        return False
    return _is_subsequence(ka, kb)


def token_matches(word: str, keyword: str, min_length: int = 4) -> bool:
    """Exact, then fuzzy (≤1 edit), then phonetic match, like the wake word.

    Fuzzy and phonetic fallbacks only apply to keywords of at least
    ``min_length`` so short, generic words do not match broadly.
    """
    if word == keyword:
        return True
    if len(keyword) < min_length:
        return False
    return fuzzy_equals(word, keyword) or phonetically_equivalent(word, keyword)
