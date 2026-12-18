from dataclasses import dataclass
from enum import Enum
from urllib.parse import urlparse

from luna import config
from luna.domain.matching import fuzzy_equals, token_matches
from luna.domain.normalizer import normalize, words

FORBIDDEN_WORDS = frozenset({
    "borrar", "borra", "eliminar", "elimina", "remover", "rm",
    "apagar", "apaga", "reiniciar", "reinicia", "suspender", "suspende", "bloquear",
    "sudo", "instalar", "instala", "desinstalar", "desinstala",
    "formatear", "formatea", "partición", "particionar", "disco",
    "contraseña", "password", "root", "configuración del sistema", "update",
})


class ActionId(Enum):
    OPEN_BROWSER = "open_browser"
    OPEN_WEBAPP = "open_webapp"
    OPEN_URL = "open_url"
    OPEN_NVIM = "open_nvim"
    OPEN_TERMINAL = "open_terminal"
    OPEN_FOLDER = "open_folder"
    OPEN_FILE_MANAGER = "open_file_manager"
    MEDIA_PAUSE = "media_pause"
    MEDIA_RESUME = "media_resume"
    MEDIA_NEXT = "media_next"
    MEDIA_PREV = "media_prev"
    PLAY_MUSIC = "play_music"
    PLAY_MEDIA = "play_media"
    SYSTEM_ACTIVITY = "system_activity"
    LAUNCH_SYSTEM_MONITOR = "launch_system_monitor"


@dataclass(frozen=True)
class ActionRequest:
    action_id: ActionId
    params: tuple[str, ...] = ()


_OPENERS = frozenset({"abre", "abrir", "abra", "abreme", "lanza", "lanzar"})
_CONNECTORS = frozenset({"el", "la", "los", "las", "de", "del", "en", "sobre"})
_ARTICLES = frozenset({"un", "una", "unos", "unas", "el", "la", "los", "las"})
_BROWSER_WORDS = frozenset({"navegador", "browser"})
_NVIM_WORDS = frozenset({"neovim", "nvim", "editor"})
_TERMINAL_WORDS = frozenset({"terminal", "consola"})
_FOLDER_WORDS = frozenset({"carpeta", "carpetas", "directorio", "directorios"})
_PROJECT_WORDS = frozenset({"proyecto", "proyectos"})
_FM_WORDS = frozenset({"explorador", "gestor", "administrador"})
_FILE_WORDS = frozenset({"archivos", "archivo", "ficheros", "fichero"})
_WEBAPP_WORDS = frozenset(config.WEB_APPS)

_MONITOR_WORDS = frozenset({"monitor"})
_TRANSPORT_PAUSE_WORDS = frozenset({"pausa", "pausar", "para"})
_TRANSPORT_RESUME_WORDS = frozenset({"reanuda", "reanudar"})
_TRANSPORT_NEXT_WORDS = frozenset({"siguiente"})
_TRANSPORT_PREV_WORDS = frozenset({"anterior"})
_PLAYBACK_VERBS = frozenset({"reproduce", "reproducir", "pon", "ponme"})
_MUSIC_WORDS = frozenset({"musica"})
_MEDIA_TYPE_WORDS = frozenset({"video", "videos", "pelicula", "cancion", "canciones"})
_ACTIVITY_VERBS = frozenset({"muestra", "mostrar", "dime"})
_ACTIVITY_KEYWORDS = frozenset({"actividad", "recursos"})

_ACCENT_MAP = str.maketrans("áéíóúüñÁÉÍÓÚÜÑ", "aeiouunAEIOUUN")


def strip_accents(text: str) -> str:
    """Remove common Spanish accents; other characters pass through."""
    return text.translate(_ACCENT_MAP)


def _token_matches(token: str, keyword: str) -> bool:
    """Exact, then fuzzy (≤1 edit), then phonetic match, like the wake word."""
    return token_matches(token, keyword, min_length=4)


def _words(text: str) -> list[str]:
    return [strip_accents(token) for token in words(normalize(text))]


def _match_any(tokens: list[str], keywords: frozenset[str]) -> bool:
    return any(_token_matches(token, keyword) for token in tokens for keyword in keywords)


def _strict_match_any(tokens: list[str], keywords: frozenset[str]) -> bool:
    """Exact-or-fuzzy only: common verbs must never fire via phonetic guesswork."""
    return any(
        token == keyword or (len(keyword) >= 4 and fuzzy_equals(token, keyword))
        for token in tokens
        for keyword in keywords
    )


def _matched_canonical(tokens: list[str], keywords: frozenset[str]) -> str | None:
    for token in tokens:
        for keyword in keywords:
            if _token_matches(token, keyword):
                return keyword
    return None


def is_forbidden(text: str) -> bool:
    """True when the text requests a destructive or administrative operation."""
    normalized = normalize(text)
    if not normalized:
        return False
    tokens = set(_words(normalized))
    for item in FORBIDDEN_WORDS:
        if " " in item:
            if item in normalized:
                return True
        elif item in tokens:
            return True
    return False


def _extract_name(tokens: list[str], stop_words: frozenset[str]) -> str:
    kept = [
        t
        for t in tokens
        if t not in _OPENERS
        and t not in _CONNECTORS
        and t not in _ARTICLES
        and not any(_token_matches(t, sw) for sw in stop_words)
    ]
    return " ".join(kept).strip()


def parse_command(text: str) -> ActionRequest | None:
    """Translate a spoken command into an allowed ActionRequest, or None."""
    if is_forbidden(text):
        return None
    tokens = _words(text)
    if not tokens:
        return None
    token_set = set(tokens)
    if token_set & _OPENERS:
        url = _extract_url(text)
        if url is not None:
            return ActionRequest(ActionId.OPEN_URL, (url,))
        return _parse_launch(tokens, token_set)
    return (
        _parse_transport(tokens)
        or _parse_playback(tokens, token_set)
        or _parse_activity(tokens, token_set)
    )


_COMMON_TLDS = frozenset(
    {
        "com", "es", "org", "net", "io", "dev", "ai", "app", "co", "me",
        "tv", "edu", "gov", "info", "xyz", "gg", "sh", "ly", "gl", "to",
        "cat", "eu", "fr", "de", "it", "pt", "uk", "mx", "ar", "cl", "pe",
        "uy", "ve", "ec", "online", "site", "blog", "tech", "cloud",
    }
)


def _extract_url(text: str) -> str | None:
    """Pull an explicit URL out of the utterance, normalizing bare domains.

    Only http(s) targets are returned and bare domains must use a common TLD,
    so a folder called "proyecto.luna" is not mistaken for a website.
    """
    for token in text.split():
        candidate = token.strip(".,;:!?()[]<>\"'")
        if not candidate:
            continue
        lowered = candidate.lower()
        if lowered.startswith(("http://", "https://")):
            return candidate
        if lowered.startswith("www."):
            return f"https://{candidate}"
        parsed = urlparse(f"https://{candidate}")
        host = parsed.netloc
        if "." not in host or " " in host or "@" in host:
            continue
        tld = host.rsplit(".", 1)[-1]
        if tld in _COMMON_TLDS and len(host) > len(tld) + 1:
            return f"https://{candidate}"
    return None


def _parse_launch(tokens: list[str], token_set: set[str]) -> ActionRequest | None:
    canonical = _matched_canonical(tokens, _WEBAPP_WORDS)
    if canonical is not None:
        return ActionRequest(ActionId.OPEN_WEBAPP, (canonical,))

    if _match_any(tokens, _BROWSER_WORDS):
        return ActionRequest(ActionId.OPEN_BROWSER)

    if _match_any(tokens, _FM_WORDS) and _match_any(tokens, _FILE_WORDS):
        folder = _extract_name(tokens, _FM_WORDS | _FILE_WORDS)
        return ActionRequest(ActionId.OPEN_FILE_MANAGER, (folder,) if folder else ())

    if _match_any(tokens, _NVIM_WORDS):
        folder = _extract_name(tokens, _NVIM_WORDS)
        return ActionRequest(ActionId.OPEN_NVIM, (folder,) if folder else ())

    if _match_any(tokens, _MONITOR_WORDS):
        return ActionRequest(ActionId.LAUNCH_SYSTEM_MONITOR)

    if _match_any(tokens, _FOLDER_WORDS):
        folder = _extract_name(tokens, _FOLDER_WORDS)
        if folder:
            return ActionRequest(ActionId.OPEN_FOLDER, (folder,))
        return ActionRequest(ActionId.OPEN_TERMINAL)

    if _match_any(tokens, _PROJECT_WORDS):
        folder = _extract_name(tokens, frozenset())
        return ActionRequest(ActionId.OPEN_FOLDER, (folder,) if folder else ())

    if _match_any(tokens, _TERMINAL_WORDS):
        return ActionRequest(ActionId.OPEN_TERMINAL)

    return None


def _parse_transport(tokens: list[str]) -> ActionRequest | None:
    if _strict_match_any(tokens, _TRANSPORT_PAUSE_WORDS):
        return ActionRequest(ActionId.MEDIA_PAUSE)
    if _strict_match_any(tokens, _TRANSPORT_RESUME_WORDS):
        return ActionRequest(ActionId.MEDIA_RESUME)
    if _strict_match_any(tokens, _TRANSPORT_NEXT_WORDS):
        return ActionRequest(ActionId.MEDIA_NEXT)
    if _strict_match_any(tokens, _TRANSPORT_PREV_WORDS):
        return ActionRequest(ActionId.MEDIA_PREV)
    return None


def _parse_playback(tokens: list[str], token_set: set[str]) -> ActionRequest | None:
    if not (token_set & _PLAYBACK_VERBS):
        return None
    type_word = _matched_canonical(tokens, _MEDIA_TYPE_WORDS)
    music_word = _matched_canonical(tokens, _MUSIC_WORDS)
    if type_word is None and music_word is None:
        return None
    if type_word is not None:
        stop_words = _PLAYBACK_VERBS | _MEDIA_TYPE_WORDS | _MUSIC_WORDS | _CONNECTORS
        name = _extract_name(tokens, stop_words)
        # If the type is "cancion" or "canciones" and no specific name, default to PLAY_MUSIC
        if (type_word in {"cancion", "canciones"}) and not name:
            return ActionRequest(ActionId.PLAY_MUSIC)
        if not name:
            return None
        return ActionRequest(ActionId.PLAY_MEDIA, (name,))
    return ActionRequest(ActionId.PLAY_MUSIC)


def _parse_activity(tokens: list[str], token_set: set[str]) -> ActionRequest | None:
    if not (token_set & _ACTIVITY_VERBS):
        return None
    if _match_any(tokens, _ACTIVITY_KEYWORDS):
        return ActionRequest(ActionId.SYSTEM_ACTIVITY)
    return None