from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class StrategicGoal:
  goal_id: str
  title: str
  description: str
  priority: int
  target_metric: str
  target_value: float
  current_value: float = 0.0
  required_capabilities: set[str] = field(default_factory=set)
  status: str = "active"
  created_at: str = field(default_factory=_utc_now_iso)
  updated_at: str = field(default_factory=_utc_now_iso)


class CivilizationStrategyManager:
  def __init__(self) -> None:
    self._lock = RLock()
    self._goals: dict[str, StrategicGoal] = {}

  def add_goal(
    self,
    title: str,
    description: str,
    priority: int,
    target_metric: str,
    target_value: float,
    required_capabilities: set[str] | None = None,
  ) -> StrategicGoal:
    if not title.strip() or not target_metric.strip():
      raise ValueError("Title and target metric are required.")
    if priority < 1 or priority > 10:
      raise ValueError("Priority must be between 1 and 10.")
    goal = StrategicGoal(
      goal_id=f"goal-{uuid4()}",
      title=title.strip(),
      description=description.strip(),
      priority=priority,
      target_metric=target_metric.strip(),
      target_value=float(target_value),
      required_capabilities=set(required_capabilities or set()),
    )
    with self._lock:
      self._goals[goal.goal_id] = goal
    return goal

  def update_progress(self, goal_id: str, current_value: float) -> StrategicGoal:
    with self._lock:
      goal = self._goals.get(goal_id)
      if goal is None:
        raise KeyError(f"Unknown goal id: {goal_id}")
      goal.current_value = current_value
      goal.status = "completed" if current_value >= goal.target_value else "active"
      goal.updated_at = _utc_now_iso()
      return goal

  def ranked_goals(self) -> list[StrategicGoal]:
    with self._lock:
      active = [x for x in self._goals.values() if x.status == "active"]
      return sorted(active, key=lambda g: (g.priority, g.created_at), reverse=True)

  def align_agent_to_goals(self, capabilities: set[str]) -> list[StrategicGoal]:
    with self._lock:
      active_goals = self.ranked_goals()
    return [
      goal for goal in active_goals if goal.required_capabilities.issubset(capabilities)
    ]
