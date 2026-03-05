from __future__ import annotations

from typing import Dict, List


class StrategyPlanner:
    def plan(self, goals: List[Dict[str, object]], priorities: List[Dict[str, object]]) -> Dict[str, object]:
        top_projects = priorities[:3]
        return {
            "goal_count": len(goals),
            "selected_projects": top_projects,
            "roadmap": [item.get("name", "unknown") for item in top_projects],
        }
