"""Append-only JSONL audit trail of every capability decision.

Written from the Kernel after the permission gate, never by the model. One
line per attempt so a denied call is as visible as an executed one.
"""

import json
import time
from pathlib import Path
from typing import Any

from luna import config


class AuditLog:
    """Bounded, append-only log. Failures are swallowed: auditing must never
    break a user interaction."""

    def __init__(self, path: Path = config.AUDIT_LOG_PATH) -> None:
        self._path = Path(path)

    @property
    def path(self) -> Path:
        return self._path

    def record(
        self,
        tool_id: str,
        params: tuple[str, ...],
        decision: str,
        outcome: str = "",
        source: str = "unknown",
    ) -> None:
        entry: dict[str, Any] = {
            "ts": round(time.time(), 3),
            "tool": tool_id,
            "params": list(params),
            "decision": decision,
            "source": source,
        }
        if outcome:
            entry["outcome"] = outcome
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._path, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError:
            pass
