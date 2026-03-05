from __future__ import annotations

from typing import Callable, Dict, Optional, Tuple

from query_handler import QueryRequest


QueryRule = Callable[[QueryRequest], bool]


class QueryValidator:
    def __init__(self) -> None:
        self._rules: Dict[str, QueryRule] = {}

    def register_rule(self, query_name: str, rule: QueryRule) -> None:
        if not callable(rule):
            raise TypeError("Validation rule must be callable.")
        self._rules[query_name] = rule

    def validate(self, request: QueryRequest) -> Tuple[bool, Optional[str]]:
        if not request.name:
            return False, "Query name is required."
        rule = self._rules.get(request.name)
        if rule is None:
            return True, None
        try:
            if not rule(request):
                return False, f"Validation failed for query '{request.name}'."
        except Exception as exc:
            return False, f"Validator error: {exc}"
        return True, None
