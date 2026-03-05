from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Dict, List


class StrategicMemory:
    def __init__(self) -> None:
        self._entries: List[Dict[str, object]] = []

    def store(self, entry_type: str, payload: Dict[str, object]) -> Dict[str, object]:
        entry = {
            "type": entry_type,
            "payload": deepcopy(payload),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self._entries.append(entry)
        return deepcopy(entry)

    def recall(self, entry_type: str | None = None) -> List[Dict[str, object]]:
        if entry_type is None:
            return [deepcopy(item) for item in self._entries]
        return [deepcopy(item) for item in self._entries if item.get("type") == entry_type]
