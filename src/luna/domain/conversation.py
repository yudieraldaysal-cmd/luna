from collections import deque

from luna.domain.llm import Message


class ConversationHistory:
    """Session-scoped, bounded history of user/assistant exchanges."""

    def __init__(self, max_exchanges: int) -> None:
        if max_exchanges < 1:
            raise ValueError("max_exchanges must be at least 1")
        self._max = max_exchanges
        self._exchanges: deque[tuple[str, str]] = deque(maxlen=max_exchanges)

    def add(self, user_text: str, assistant_text: str) -> None:
        if user_text.strip() and assistant_text.strip():
            self._exchanges.append((user_text.strip(), assistant_text.strip()))

    @property
    def exchanges(self) -> tuple[tuple[str, str], ...]:
        """Immutable snapshot of the stored (user, assistant) pairs."""
        return tuple(self._exchanges)

    def as_messages(self) -> tuple[Message, ...]:
        flat: list[Message] = []
        for user_text, assistant_text in self._exchanges:
            flat.append(Message("user", user_text))
            flat.append(Message("assistant", assistant_text))
        return tuple(flat)

    def __len__(self) -> int:
        return len(self._exchanges)

    def clear(self) -> None:
        self._exchanges.clear()
