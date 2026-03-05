from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Dict, List


class AuditEngine:
    def __init__(self) -> None:
        self._records: List[Dict[str, object]] = []

    def record(self, event_type: str, details: Dict[str, object]) -> Dict[str, object]:
        entry = {
            "event_type": event_type,
            "details": deepcopy(details),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self._records.append(entry)
        return deepcopy(entry)

    def list_records(self) -> List[Dict[str, object]]:
        return [deepcopy(item) for item in self._records]
