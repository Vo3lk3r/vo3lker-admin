from __future__ import annotations

from typing import Dict, List


class PriorityEngine:
    def prioritize(self, projects: List[Dict[str, object]]) -> List[Dict[str, object]]:
        ranked: List[Dict[str, object]] = []
        for item in projects:
            value = float(item.get("value", 0.0))
            urgency = float(item.get("urgency", 0.0))
            effort = float(item.get("effort", 1.0))
            priority_score = (value * 0.6) + (urgency * 0.4) - (effort * 0.3)
            enriched = dict(item)
            enriched["priority_score"] = round(priority_score, 4)
            ranked.append(enriched)
        ranked.sort(key=lambda x: float(x["priority_score"]), reverse=True)
        return ranked
