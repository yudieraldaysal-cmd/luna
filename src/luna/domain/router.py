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


@dataclass(frozen=True)
class LanguageProfile:
    lang: str
    rules: tuple[Rule, ...]
    empty_fallback: str
    unknown_fallback: str
    prompt_variants: tuple[str, ...] = ()
    unsure_variants: tuple[str, ...] = ()


_ES_WEEKDAYS = (
    "lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo",
)
_ES_MONTHS = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)


def _greet_es(_text: str) -> Response:
    return Response("¡Hola! ¿En qué te ayudo?", Intent.GREETING)


def _time_es(clock: Callable[[], datetime]) -> Callable[[str], Response]:
    def handler(_text: str) -> Response:
        return Response(f"Son las {clock():%H:%M}.", Intent.TIME)

    return handler


def _date_es(clock: Callable[[], datetime]) -> Callable[[str], Response]:
    def handler(_text: str) -> Response:
        now = clock()
        weekday = _ES_WEEKDAYS[now.weekday()]
        month = _ES_MONTHS[now.month - 1]
        return Response(f"Hoy es {weekday}, {now.day} de {month} de {now.year}.", Intent.DATE)

    return handler


def _echo_es(text: str) -> Response:
    return Response(f"Escuché: \"{text}\".", Intent.ECHO)


def _greet_en(_text: str) -> Response:
    return Response("Hello! How can I help you?", Intent.GREETING)


def _time_en(clock: Callable[[], datetime]) -> Callable[[str], Response]:
    def handler(_text: str) -> Response:
        return Response(f"The time is {clock():%I:%M %p}.", Intent.TIME)

    return handler


def _date_en(clock: Callable[[], datetime]) -> Callable[[str], Response]:
    def handler(_text: str) -> Response:
        return Response(f"Today is {clock():%A, %B %d, %Y}.", Intent.DATE)

    return handler


def _echo_en(text: str) -> Response:
    return Response(f"I heard: \"{text}\".", Intent.ECHO)


def _build_profile(lang: str, clock: Callable[[], datetime]) -> LanguageProfile:
    if lang == "es":
        return LanguageProfile(
            lang=lang,
            rules=(
                Rule(Intent.GREETING, ("hola", "buenas", "buenos días", "buenas tardes", "buenas noches", "saludos"), _greet_es),
                Rule(Intent.TIME, ("hora", "qué hora"), _time_es(clock)),
                Rule(Intent.DATE, ("fecha", "qué día", "hoy", "qué fecha"), _date_es(clock)),
                Rule(Intent.ECHO, ("prueba",), _echo_es),
            ),
            empty_fallback="No entendí eso. ¿Puedes repetir?",
            unknown_fallback="No estoy seguro de cómo ayudar con eso todavía.",
            prompt_variants=("¿Dime?", "Dime, te escucho.", "Escucho, ¿qué necesitas?"),
            unsure_variants=(
                "No te escuché bien, ¿podrías repetirlo?",
                "No entendí lo que dijiste, ¿puedes repetirlo?",
                "Perdón, no capté bien tu petición, ¿podrías repetirla?",
            ),
        )
    if lang == "en":
        return LanguageProfile(
            lang=lang,
            rules=(
                Rule(Intent.GREETING, ("hello", "hi", "hey", "good morning", "good afternoon", "good evening"), _greet_en),
                Rule(Intent.TIME, ("time", "o'clock", "what time"), _time_en(clock)),
                Rule(Intent.DATE, ("date", "today", "what day"), _date_en(clock)),
                Rule(Intent.ECHO, ("test",), _echo_en),
            ),
            empty_fallback="I did not catch that. Could you repeat it?",
            unknown_fallback="I'm not sure how to help with that yet.",
            prompt_variants=("Yes?", "Yes? What do you need?"),
            unsure_variants=(
                "I didn't catch that. Could you repeat it?",
                "Sorry, I didn't understand. Could you say it again?",
            ),
        )
    raise ValueError(f"Unsupported language: {lang!r}")


class Router:
    """Deterministic, rule-based response layer for Level-0 requests."""

    def __init__(self, clock: Callable[[], datetime] | None = None, lang: str = "es") -> None:
        self._clock = clock or datetime.now
        self._profile = _build_profile(lang, self._clock)

    @property
    def lang(self) -> str:
        return self._profile.lang

    def respond(self, text: str) -> Response:
        normalized = normalize(text)
        if not normalized:
            return Response(self._profile.empty_fallback, Intent.FALLBACK)
        tokens = set(words(normalized))
        for rule in self._profile.rules:
            for keyword in rule.keywords:
                if " " in keyword:
                    matched = keyword in normalized
                else:
                    matched = keyword in tokens
                if matched:
                    return rule.handler(normalized)
        return Response(self._profile.unknown_fallback, Intent.FALLBACK)

    @property
    def prompt_variants(self) -> tuple[str, ...]:
        return self._profile.prompt_variants

    @property
    def unsure_variants(self) -> tuple[str, ...]:
        return self._profile.unsure_variants