"""Control phrases that switch Luna's interaction modes.

They are handled before routing so they work from voice (with or without the
wake word), from typed text and from the web UI. Matching is exact on the
normalized utterance: a control phrase must never fire by accident inside a
normal sentence.
"""

import enum

from luna.domain.normalizer import normalize


class ControlCommand(str, enum.Enum):
    CONVERSATIONAL_ON = "conversational_on"
    CONVERSATIONAL_OFF = "conversational_off"
    VOICE_MODE_ON = "voice_mode_on"
    VOICE_MODE_OFF = "voice_mode_off"


# Longest / most specific first so "modo voz total" cannot shadow its negation.
_VOICE_MODE_OFF = (
    "desactivar modo voz total",
    "desactivar el modo voz total",
    "desactiva modo voz total",
    "desactiva el modo voz total",
    "desactiva la voz total",
    "modo voz normal",
    "modo de voz normal",
    "salir de modo voz total",
    "salir del modo voz total",
    "desactivar voz total",
    "parar modo voz total",
)
_VOICE_MODE_ON = (
    "modo voz total",
    "activar modo voz total",
    "activar el modo voz total",
    "activa modo voz total",
    "activa el modo voz total",
    "modo de voz total",
    "modo manos libres",
    "activar modo manos libres",
    "modo escucha continua",
)
_CONVERSATIONAL_OFF = (
    "desactivar modo charla",
    "desactivar el modo charla",
    "desactiva modo charla",
    "desactiva el modo charla",
    "modo normal",
    "salir de modo charla",
)
_CONVERSATIONAL_ON = (
    "modo charla",
    "activar modo charla",
    "activar el modo charla",
    "activa modo charla",
    "modo conversacion",
    "activar modo conversacion",
)


def _candidates(text: str) -> tuple[str, ...]:
    normalized = normalize(text)
    if not normalized:
        return ()
    # Drop a leading wake word so "Luna, modo voz total" is understood too.
    if normalized.startswith("luna "):
        normalized = normalized[len("luna ") :]
    variants = {normalized}
    # Tolerate the common "modo de voz total" / "modo de charla" phrasing.
    variants.add(normalized.replace("modo de ", "modo ", 1))
    return tuple(variants)


def detect_control(text: str) -> ControlCommand | None:
    """Return the mode command encoded in the utterance, if any."""
    for candidate in _candidates(text):
        if candidate in _VOICE_MODE_OFF:
            return ControlCommand.VOICE_MODE_OFF
        if candidate in _VOICE_MODE_ON:
            return ControlCommand.VOICE_MODE_ON
        if candidate in _CONVERSATIONAL_OFF:
            return ControlCommand.CONVERSATIONAL_OFF
        if candidate in _CONVERSATIONAL_ON:
            return ControlCommand.CONVERSATIONAL_ON
    return None


def is_control_phrase(text: str) -> bool:
    """True when the utterance is a mode switch (used to bypass the wake gate)."""
    return detect_control(text) is not None
