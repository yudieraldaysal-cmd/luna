"""Typed description of everything Luna is allowed to do.

Adding a capability means: a member in :class:`luna.domain.actions.ActionId`,
a :class:`ToolSpec` in :mod:`luna.domain.capabilities.catalog`, a parser rule
in :mod:`luna.domain.actions` and a handler in the executor. Keeping the
description close to the identity enum preserves static typing instead of
hiding the contract in strings.
"""

import enum
from dataclasses import dataclass

from luna.domain.actions import ActionId


class RiskLevel(str, enum.Enum):
    """How much damage a capability could do if it misfires."""

    READ = "read"
    LAUNCH = "launch"
    MUTATE = "mutate"
    FORBIDDEN = "forbidden"


class ParamKind(str, enum.Enum):
    """Semantic kind of a parameter, checked before touching the system."""

    NAME = "name"
    URL = "url"
    TEXT = "text"


@dataclass(frozen=True)
class ParamSpec:
    kind: ParamKind
    required: bool = False
    max_length: int = 200


@dataclass(frozen=True)
class ToolSpec:
    action_id: ActionId
    label: str
    risk: RiskLevel
    description: str = ""
    params: tuple[ParamSpec, ...] = ()
    requires_confirmation: bool = False

    @property
    def tool_id(self) -> str:
        return self.action_id.value


@dataclass(frozen=True)
class ToolCall:
    """A concrete invocation, produced after the parser matched an utterance."""

    tool_id: str
    params: tuple[str, ...] = ()

    @classmethod
    def from_action(cls, action_id: ActionId, params: tuple[str, ...] = ()) -> "ToolCall":
        return cls(action_id.value, params)
