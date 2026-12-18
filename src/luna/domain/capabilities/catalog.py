"""Default capability catalog for Luna v0.1.

Every entry is read-only metadata: it does not execute anything. The executor
and the permission gate consume it, so safety rules live in one place.
"""

from luna.domain.actions import ActionId
from luna.domain.capabilities.spec import ParamKind, ParamSpec, RiskLevel, ToolSpec

_TOOL_SPECS: tuple[ToolSpec, ...] = (
    ToolSpec(
        ActionId.OPEN_BROWSER,
        "Abrir el navegador",
        RiskLevel.LAUNCH,
        "Abre el navegador por defecto del sistema.",
    ),
    ToolSpec(
        ActionId.OPEN_WEBAPP,
        "Abrir un sitio conocido",
        RiskLevel.LAUNCH,
        "Abre YouTube o WhatsApp en el navegador o como web-app.",
        params=(ParamSpec(ParamKind.NAME, required=True, max_length=40),),
    ),
    ToolSpec(
        ActionId.OPEN_URL,
        "Abrir una URL",
        RiskLevel.LAUNCH,
        "Abre una dirección web explícita en el navegador.",
        params=(ParamSpec(ParamKind.URL, required=True, max_length=2048),),
    ),
    ToolSpec(
        ActionId.OPEN_NVIM,
        "Abrir Neovim",
        RiskLevel.LAUNCH,
        "Abre Neovim en la carpeta indicada o en el home.",
        params=(ParamSpec(ParamKind.NAME, max_length=120),),
    ),
    ToolSpec(
        ActionId.OPEN_TERMINAL,
        "Abrir la terminal",
        RiskLevel.LAUNCH,
        "Abre una terminal nueva.",
    ),
    ToolSpec(
        ActionId.OPEN_FOLDER,
        "Abrir una carpeta",
        RiskLevel.LAUNCH,
        "Abre una terminal en la carpeta indicada.",
        params=(ParamSpec(ParamKind.NAME, max_length=120),),
    ),
    ToolSpec(
        ActionId.OPEN_FILE_MANAGER,
        "Abrir el gestor de archivos",
        RiskLevel.LAUNCH,
        "Abre el gestor de archivos en la carpeta indicada.",
        params=(ParamSpec(ParamKind.NAME, max_length=120),),
    ),
    ToolSpec(
        ActionId.MEDIA_PAUSE,
        "Pausar la reproducción",
        RiskLevel.LAUNCH,
        "Pausa el reproductor activo mediante playerctl.",
    ),
    ToolSpec(
        ActionId.MEDIA_RESUME,
        "Reanudar la reproducción",
        RiskLevel.LAUNCH,
        "Reanuda el reproductor activo mediante playerctl.",
    ),
    ToolSpec(
        ActionId.MEDIA_NEXT,
        "Siguiente pista",
        RiskLevel.LAUNCH,
        "Salta a la siguiente pista.",
    ),
    ToolSpec(
        ActionId.MEDIA_PREV,
        "Pista anterior",
        RiskLevel.LAUNCH,
        "Vuelve a la pista anterior.",
    ),
    ToolSpec(
        ActionId.PLAY_MUSIC,
        "Reproducir música",
        RiskLevel.LAUNCH,
        "Reanuda la música o reproduce la biblioteca en aleatorio.",
    ),
    ToolSpec(
        ActionId.PLAY_MEDIA,
        "Reproducir un archivo",
        RiskLevel.LAUNCH,
        "Reproduce un vídeo o canción concreta de la biblioteca.",
        params=(ParamSpec(ParamKind.NAME, required=True, max_length=160),),
    ),
    ToolSpec(
        ActionId.SYSTEM_ACTIVITY,
        "Consultar la actividad del sistema",
        RiskLevel.READ,
        "Lee CPU y memoria desde /proc. No modifica nada.",
    ),
    ToolSpec(
        ActionId.LAUNCH_SYSTEM_MONITOR,
        "Abrir el monitor del sistema",
        RiskLevel.LAUNCH,
        "Abre btop en una terminal.",
    ),
)


class CapabilityRegistry:
    """Lookup of every known capability by its action id."""

    def __init__(self, specs: tuple[ToolSpec, ...] = _TOOL_SPECS) -> None:
        self._specs = {spec.action_id: spec for spec in specs}
        if len(self._specs) != len(specs):
            raise ValueError("duplicate capability in catalog")

    def get(self, action_id: ActionId) -> ToolSpec | None:
        return self._specs.get(action_id)

    def all(self) -> tuple[ToolSpec, ...]:
        return tuple(self._specs.values())

    def __contains__(self, action_id: object) -> bool:
        return action_id in self._specs


REGISTRY = CapabilityRegistry()
