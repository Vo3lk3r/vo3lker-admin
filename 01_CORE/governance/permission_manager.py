from __future__ import annotations

from typing import Dict, Iterable, Set


class PermissionManager:
    def __init__(self) -> None:
        self._permissions: Dict[str, Set[str]] = {}

    def grant(self, actor: str, capabilities: Iterable[str]) -> None:
        self._permissions[actor] = set(capabilities)

    def is_allowed(self, actor: str, capability: str) -> bool:
        allowed = self._permissions.get(actor)
        if allowed is None:
            return False
        return capability in allowed
