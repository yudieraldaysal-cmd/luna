"""Validation of a capability call against its declared spec."""

from urllib.parse import urlparse

from luna import config
from luna.domain.actions import ActionRequest
from luna.domain.capabilities.catalog import REGISTRY
from luna.domain.capabilities.spec import ParamKind, ToolSpec


def validate(request: ActionRequest) -> tuple[ToolSpec | None, str | None]:
    """Return ``(spec, error)``; error is None when the call is well formed.

    Validation is deliberately conservative: unknown capabilities are rejected,
    parameters are bounded in length and URLs are restricted to the configured
    schemes. Filesystem safety stays in the executor, which resolves names
    under allowed roots.
    """
    spec = REGISTRY.get(request.action_id)
    if spec is None:
        return None, "capacidad desconocida"

    if len(request.params) > len(spec.params):
        return spec, "demasiados parámetros"

    for index, param_spec in enumerate(spec.params):
        value = request.params[index] if index < len(request.params) else ""
        if not value:
            if param_spec.required:
                return spec, f"falta el parámetro {index + 1}"
            continue
        if len(value) > param_spec.max_length:
            return spec, f"parámetro {index + 1} demasiado largo"
        if param_spec.kind is ParamKind.URL:
            parsed = urlparse(value)
            if parsed.scheme not in config.ALLOWED_URL_SCHEMES or not parsed.netloc:
                return spec, "URL no permitida"

    return spec, None
