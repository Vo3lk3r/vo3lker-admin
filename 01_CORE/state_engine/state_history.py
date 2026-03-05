from __future__ import annotations

from collections import deque
from copy import deepcopy
from typing import Any, Deque, Dict, List


class StateHistory:
    def __init__(self, max_items: int = 1000) -> None:
        self._entries: Deque[Dict[str, Any]] = deque(maxlen=max_items)

    def append(self, entry: Dict[str, Any]) -> None:
        self._entries.append(deepcopy(entry))

    def list_entries(self) -> List[Dict[str, Any]]:
        return [deepcopy(item) for item in self._entries]

    def last(self) -> Dict[str, Any] | None:
        if not self._entries:
            return None
        return deepcopy(self._entries[-1])
