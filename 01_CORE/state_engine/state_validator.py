from __future__ import annotations

from typing import Any, Callable, Dict, Optional, Tuple


TransitionRule = Callable[[Dict[str, Any], Dict[str, Any]], bool]


class StateValidator:
    def __init__(self) -> None:
        self._rules: Dict[str, TransitionRule] = {}

    def register_transition_rule(self, state_domain: str, rule: TransitionRule) -> None:
        if not callable(rule):
            raise TypeError("Transition rule must be callable.")
        self._rules[state_domain] = rule

    def validate_transition(
        self,
        state_domain: str,
        old_state: Dict[str, Any],
        new_state: Dict[str, Any],
    ) -> Tuple[bool, Optional[str]]:
        rule = self._rules.get(state_domain)
        if rule is None:
            return True, None
        try:
            if not rule(old_state, new_state):
                return False, f"Invalid transition for '{state_domain}'."
        except Exception as exc:
            return False, f"Transition validator error: {exc}"
        return True, None
