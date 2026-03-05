from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from goal_manager import StrategicGoal


@dataclass(slots=True)
class LongTermPlan:
  goal_id: str
  milestones: list[dict[str, Any]] = field(default_factory=list)
  horizon: str = "12m"
  metadata: dict[str, Any] = field(default_factory=dict)


class LongTermPlanner:
  def build_long_term_plan(self, goal: StrategicGoal) -> LongTermPlan:
    milestones = [
      {"phase": "Q1", "target": "baseline_stability"},
      {"phase": "Q2", "target": "scaling_execution"},
      {"phase": "Q3", "target": "optimization_and_growth"},
      {"phase": "Q4", "target": "governed_expansion"},
    ]
    return LongTermPlan(
      goal_id=goal.goal_id,
      milestones=milestones,
      horizon=goal.horizon,
      metadata={"priority": goal.priority, "title": goal.title},
    )

