from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class StrategicGoal:
  goal_id: str
  title: str
  horizon: str
  priority: int = 5
  target_metrics: dict[str, float] = field(default_factory=dict)
  metadata: dict[str, Any] = field(default_factory=dict)
  status: str = "active"
  created_at: str = field(default_factory=_utc_now_iso)


class GoalManager:
  def __init__(self) -> None:
    self._lock = RLock()
    self._goals: dict[str, StrategicGoal] = {}

  def manage_long_term_goals(
    self,
    title: str,
    horizon: str = "12m",
    priority: int = 5,
    target_metrics: dict[str, float] | None = None,
    metadata: dict[str, Any] | None = None,
  ) -> StrategicGoal:
    if not title.strip():
      raise ValueError("Goal title is required.")
    goal = StrategicGoal(
      goal_id=f"goal-{uuid4()}",
      title=title.strip(),
      horizon=horizon.strip() or "12m",
      priority=max(1, min(10, priority)),
      target_metrics=dict(target_metrics or {}),
      metadata=dict(metadata or {}),
    )
    with self._lock:
      self._goals[goal.goal_id] = goal
      return goal

  def list_goals(self, status: str | None = None) -> list[StrategicGoal]:
    with self._lock:
      rows = list(self._goals.values())
      if status is None:
        return rows
      return [x for x in rows if x.status == status]

