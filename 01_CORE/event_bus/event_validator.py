from __future__ import annotations

from typing import Callable, Dict, Optional, Tuple

from event_registry import Event


EventRule = Callable[[Event], bool]


class EventValidator:
    def __init__(self) -> None:
        self._rules: Dict[str, EventRule] = {}

    def register_rule(self, event_name: str, rule: EventRule) -> None:
        if not callable(rule):
            raise TypeError("Validation rule must be callable.")
        self._rules[event_name] = rule

    def validate(self, event: Event) -> Tuple[bool, Optional[str]]:
        if not event.name:
            return False, "Event name is required."
        rule = self._rules.get(event.name)
        if rule is None:
            return True, None
        try:
            if not rule(event):
                return False, f"Validation failed for event '{event.name}'."
        except Exception as exc:
            return False, f"Validator error: {exc}"
        return True, None
