import re

def normalize(text: str) -> str:
    """Lowercase, strip punctuation, and collapse whitespace."""
    lowered = text.lower()
    stripped = re.sub(r"[^\w\s]", "", lowered, flags=re.UNICODE)
    collapsed = re.sub(r"\s+", " ", stripped)
    return collapsed.strip()


def words(text: str) -> list[str]:
    """Split normalized text into words."""
    return normalize(text).split()