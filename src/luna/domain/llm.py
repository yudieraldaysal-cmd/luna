from dataclasses import dataclass
from typing import Literal, Protocol

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True)
class Message:
    role: Role
    content: str


@dataclass(frozen=True)
class Completion:
    text: str
    finish_reason: str = "stop"


class LanguageModel(Protocol):
    """Produces a conversational completion from a list of chat messages."""

    def complete(self, messages: tuple[Message, ...]) -> Completion:
        """Generate one bounded reply for the given chat transcript."""
        ...
