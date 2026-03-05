from __future__ import annotations

from typing import Dict, Iterable

from query_handler import QueryRequest


class PermissionLayer:
    def __init__(self) -> None:
        self._allow_map: Dict[str, set[str]] = {}

    def allow(self, query_name: str, callers: Iterable[str]) -> None:
        self._allow_map[query_name] = set(callers)

    def is_allowed(self, request: QueryRequest) -> bool:
        allowed = self._allow_map.get(request.name)
        if allowed is None:
            return True
        return request.caller in allowed
