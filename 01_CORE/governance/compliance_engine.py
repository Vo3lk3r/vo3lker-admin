from __future__ import annotations

from typing import Dict, Iterable


class ComplianceEngine:
    def __init__(self) -> None:
        self._required_fields = {"actor", "capability", "intent"}

    def check(self, action: Dict[str, object], required_fields: Iterable[str] | None = None) -> Dict[str, object]:
        needed = set(required_fields or self._required_fields)
        missing = sorted([field for field in needed if field not in action or action.get(field) in (None, "")])
        return {
            "compliant": len(missing) == 0,
            "missing_fields": missing,
        }
