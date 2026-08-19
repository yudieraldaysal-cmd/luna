import enum
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from luna.domain.normalizer import normalize, words


class Intent(enum.Enum):
    GREETING = "greeting"
    TIME = "time"
    DATE = "date"
    ECHO = "echo"
    FALLBACK = "fallback"


@dataclass(frozen=True)
class Response:
    text: str
    intent: Intent


@dataclass(frozen=True)
class Rule:
    intent: Intent
    keywords: tuple[str, ...]
    handler: Callable[[str], Response]


class Router:
    """Deterministic, rule-based response layer for Level-0 requests."""

    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self._clock = clock or datetime.now
        self._rules: tuple[Rule, ...] = (
            Rule(Intent.GREETING, ("hello", "hi", "hey", "good morning", "good afternoon", "good evening"), self._greet),
            Rule(Intent.TIME, ("time", "o'clock", "what time"), self._current_time),
            Rule(Intent.DATE, ("date", "today", "what day"), self._current_date),
            Rule(Intent.ECHO, ("test",), self._echo),
        )

    def respond(self, text: str) -> Response:
        normalized = normalize(text)
        if not normalized:
            return Response("I did not catch that. Could you repeat it?", Intent.FALLBACK)
        tokens = set(words(normalized))
        for rule in self._rules:
            for keyword in rule.keywords:
                if " " in keyword:
                    matched = keyword in normalized
                else:
                    matched = keyword in tokens
                if matched:
                    return rule.handler(normalized)
        return Response("I'm not sure how to help with that yet.", Intent.FALLBACK)

    def _greet(self, _text: str) -> Response:
        return Response("Hello! How can I help you?", Intent.GREETING)

    def _current_time(self, _text: str) -> Response:
        now = self._clock()
        return Response(f"The time is {now:%I:%M %p}.", Intent.TIME)

    def _current_date(self, _text: str) -> Response:
        now = self._clock()
        return Response(f"Today is {now:%A, %B %d, %Y}.", Intent.DATE)

    def _echo(self, text: str) -> Response:
        return Response(f"I heard: \"{text}\".", Intent.ECHO)