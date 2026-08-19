_VOWELS = frozenset("aeiouy")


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


def phonetically_equivalent(a: str, b: str) -> bool:
    """True when the consonant skeletons differ by at most one edit."""
    ka = phonetic_key(a)
    kb = phonetic_key(b)
    if not ka or not kb:
        return False
    return abs(len(ka) - len(kb)) <= 1 and levenshtein(ka, kb) <= 1