from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List


class GoalEngine:
    def __init__(self) -> None:
        self._goals: List[Dict[str, object]] = []

    def define_goal(self, name: str, metric: str, target: float, deadline: str | None = None) -> Dict[str, object]:
        goal = {
            "name": name,
            "metric": metric,
            "target": float(target),
            "deadline": deadline,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._goals.append(goal)
        return dict(goal)

    def list_goals(self) -> List[Dict[str, object]]:
        return [dict(item) for item in self._goals]
