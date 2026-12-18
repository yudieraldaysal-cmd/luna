import enum


class InteractionMode(str, enum.Enum):
    """Where Luna is listening from: idle (background) or an active session."""

    BACKGROUND = "background"
    FOREGROUND = "foreground"
