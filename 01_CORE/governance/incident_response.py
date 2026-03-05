from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List


class IncidentResponse:
    def __init__(self) -> None:
        self._incidents: List[Dict[str, object]] = []

    def open_incident(self, action: Dict[str, object], reason: str, severity: str = "medium") -> Dict[str, object]:
        incident = {
            "id": f"INC-{len(self._incidents) + 1:05d}",
            "reason": reason,
            "severity": severity,
            "action": action,
            "status": "open",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._incidents.append(incident)
        return dict(incident)

    def list_incidents(self) -> List[Dict[str, object]]:
        return [dict(item) for item in self._incidents]
