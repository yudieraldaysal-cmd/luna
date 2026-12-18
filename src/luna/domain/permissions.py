"""Permission gate: the only place that decides if a call may run.

The Kernel (not the model) owns this decision. Today every catalog capability
is either read-only or a whitelisted launch, so the gate simply denies
unknown, explicitly forbidden or confirmation-requiring tools. The policy is
parameterised so future risky capabilities can be enrolled without touching
call sites.
"""

import enum
from dataclasses import dataclass

from luna.domain.actions import ActionId, ActionRequest
from luna.domain.capabilities.catalog import REGISTRY
from luna.domain.capabilities.spec import RiskLevel


class Decision(str, enum.Enum):
    ALLOW = "allow"
    DENY = "deny"
    CONFIRM = "confirm"


@dataclass(frozen=True)
class PermissionResult:
    decision: Decision
    reason: str = ""

    @property
    def allowed(self) -> bool:
        return self.decision is Decision.ALLOW


class PermissionGate:
    def __init__(
        self,
        denied: frozenset[ActionId] = frozenset(),
        allowed_risks: frozenset[RiskLevel] = frozenset(
            {RiskLevel.READ, RiskLevel.LAUNCH}
        ),
    ) -> None:
        self._denied = denied
        self._allowed_risks = allowed_risks

    def check(self, request: ActionRequest) -> PermissionResult:
        if request.action_id in self._denied:
            return PermissionResult(Decision.DENY, "capacidad desactivada")
        spec = REGISTRY.get(request.action_id)
        if spec is None:
            return PermissionResult(Decision.DENY, "capacidad desconocida")
        if spec.risk is RiskLevel.FORBIDDEN or spec.risk not in self._allowed_risks:
            return PermissionResult(Decision.DENY, "riesgo no permitido")
        if spec.requires_confirmation:
            return PermissionResult(Decision.CONFIRM, "requiere confirmación")
        return PermissionResult(Decision.ALLOW)
