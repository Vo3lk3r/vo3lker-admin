from __future__ import annotations

from typing import Callable, Dict, Optional


PolicyRule = Callable[[dict], bool]


class PolicyEngine:
    def __init__(self) -> None:
        self._policies: Dict[str, PolicyRule] = {}
        self._descriptions: Dict[str, str] = {}

    def define_policy(self, name: str, rule: PolicyRule, description: str = "") -> None:
        if not name:
            raise ValueError("Policy name cannot be empty.")
        if not callable(rule):
            raise TypeError("Policy rule must be callable.")
        self._policies[name] = rule
        self._descriptions[name] = description

    def evaluate(self, action: dict) -> Dict[str, Optional[str]]:
        for name, rule in self._policies.items():
            try:
                if not rule(action):
                    return {"allowed": False, "failed_policy": name, "reason": self._descriptions.get(name) or f"Policy '{name}' rejected action."}
            except Exception as exc:
                return {"allowed": False, "failed_policy": name, "reason": f"Policy '{name}' error: {exc}"}
        return {"allowed": True, "failed_policy": None, "reason": None}
