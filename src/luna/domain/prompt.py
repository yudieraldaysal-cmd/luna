import os
from pathlib import Path
from typing import Optional, Tuple, Dict, List

from luna import config
from luna.domain.llm import Message

# Constants
PERSONALITY_DIR = config.BASE_DIR / "assets" / "personality"
PERSONALITY_FILE = PERSONALITY_DIR / "luna_base.toml"

# Default personality traits
DEFAULT_PERSONALITY = {
    "humor": "moderate",
    "sarcasm": "low",
    "curiosity": "moderate",
    "amability": "high",
    "seriousness": "moderate",
}


def _load_personality_traits() -> Dict[str, str]:
    """Load personality traits from the TOML file, falling back to defaults."""
    if PERSONALITY_FILE.exists():
        try:
            import tomllib  # Python 3.11+
        except ImportError:
            import tomli as tomllib  # fallback

        with open(PERSONALITY_FILE, "rb") as f:
            data = tomllib.load(f)
        traits = data.get("traits", {})
        # Merge with defaults: present traits override defaults
        result = dict(DEFAULT_PERSONALITY)
        result.update(traits)
        return result
    return dict(DEFAULT_PERSONALITY)


def _build_personality_directives(traits: Dict[str, str]) -> str:
    """Build the personality block to append to the system prompt."""
    humor = traits.get("humor", "moderate")
    sarcasm = traits.get("sarcasm", "low")
    curiosity = traits.get("curiosity", "moderate")
    amability = traits.get("amability", "high")
    seriousness = traits.get("seriousness", "moderate")

    sarcasm_restriction = ""
    if sarcasm == "low":
        sarcasm_restriction = (
            "# Directive: Do not be sarcastic when the user seems upset. "
            "Show curiosity about the user's needs instead.\n"
        )

    directives = (
        f"# Personality\n"
        f"- humor: {humor}\n"
        f"- sarcasm: {sarcasm} {sarcasm_restriction}"
        f"- curiosity: {curiosity}\n"
        f"- amability: {amability}\n"
        f"- seriousness: {seriousness}\n"
        f"# Directive: be friendly and natural. Use moderate humor. "
        f"Do not be sarcastic when the user seems upset. "
        f"Show curiosity about the user's needs. "
        f"Be amable and supportive. Maintain a moderate level of seriousness.\n"
    )
    return directives


class PromptBuilder:
    """Compiles Luna's identity, session history and the user utterance into chat messages."""

    def __init__(
        self,
        identity: Optional[str] = None,
        personality_path: Optional[Path] = None,
        traits: Optional[Dict[str, str]] = None,
    ) -> None:
        self._identity = identity or (
            "Eres Luna, una presencia digital que acompaña al usuario en su ordenador. "
            "Hablas en español de forma natural, cercana y serena. Eres curiosa, "
            "confiable y directa. Puedes usar humor ligero cuando el momento lo permite. "
            "Eres honesta: si no sabes algo, lo dices; nunca finges capacidades que no "
            "tienes y nunca finges ser humana."
        )
        self._personality_traits = dict(DEFAULT_PERSONALITY)
        if traits is not None:
            self._personality_traits.update(traits)
        else:
            self._personality_traits = _load_personality_traits()
        # Build the system prompt with personality injection
        self._system_prompt = self._identity + "\n\n" + _build_personality_directives(
            self._personality_traits
        )

    @property
    def personality_traits(self) -> Dict[str, str]:
        """Current traits, safe to read without touching private state."""
        return dict(self._personality_traits)

    def build(
        self,
        user_text: str,
        history: Optional[object] = None,  # ConversationHistory | None
    ) -> Tuple[Message, ...]:
        """Build the chat message tuple for the LLM call."""
        messages: List[Message] = [Message("system", self._system_prompt)]
        if history is not None:
            messages.extend(history.as_messages())
        messages.append(Message("user", user_text))
        return tuple(messages)
