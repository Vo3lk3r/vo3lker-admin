from __future__ import annotations

from typing import Dict, List


class GovernanceDashboard:
    @staticmethod
    def render(metrics: Dict[str, int], trust_scores: Dict[str, int], incidents: List[Dict[str, object]]) -> Dict[str, object]:
        return {
            "summary": {
                "actions_evaluated": metrics.get("actions_evaluated", 0),
                "allowed": metrics.get("allowed", 0),
                "blocked": metrics.get("blocked", 0),
                "incidents_opened": len(incidents),
            },
            "trust_scores": dict(trust_scores),
            "incidents": list(incidents),
        }
