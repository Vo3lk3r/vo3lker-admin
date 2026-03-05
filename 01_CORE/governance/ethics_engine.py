from __future__ import annotations

from typing import Dict


class EthicsEngine:
    def __init__(self) -> None:
        self._blocked_intents = {"harm", "exploit", "bypass_security"}

    def evaluate(self, action: Dict[str, object]) -> Dict[str, object]:
        intent = str(action.get("intent", "")).strip().lower()
        blocked = intent in self._blocked_intents
        return {
            "ethical": not blocked,
            "reason": None if not blocked else f"Intent '{intent}' violates ethics policy.",
        }
