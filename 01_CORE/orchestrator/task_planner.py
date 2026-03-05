from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class GoalSpec:
  goal_id: str
  title: str
  objective: str
  constraints: dict[str, Any] = field(default_factory=dict)
  acceptance_criteria: list[str] = field(default_factory=list)
  created_at: str = field(default_factory=_utc_now_iso)


@dataclass(slots=True)
class PlannedTask:
  task_id: str
  goal_id: str
  title: str
  description: str
  required_capabilities: set[str] = field(default_factory=set)
  estimated_effort: int = 1
  priority: int = 5
  dependencies: set[str] = field(default_factory=set)
  metadata: dict[str, Any] = field(default_factory=dict)


class TaskPlanner:
  def __init__(self) -> None:
    self._lock = RLock()
    self._goals: dict[str, GoalSpec] = {}
    self._tasks_by_goal: dict[str, list[PlannedTask]] = {}

  def create_goal(
    self,
    title: str,
    objective: str,
    constraints: dict[str, Any] | None = None,
    acceptance_criteria: list[str] | None = None,
  ) -> GoalSpec:
    if not title.strip() or not objective.strip():
      raise ValueError("Goal title and objective are required.")
    goal = GoalSpec(
      goal_id=f"goal-{uuid4()}",
      title=title.strip(),
      objective=objective.strip(),
      constraints=dict(constraints or {}),
      acceptance_criteria=list(acceptance_criteria or []),
    )
    with self._lock:
      self._goals[goal.goal_id] = goal
      self._tasks_by_goal.setdefault(goal.goal_id, [])
    return goal

  def plan_tasks(
    self,
    goal_id: str,
    phases: list[tuple[str, set[str]]] | None = None,
  ) -> list[PlannedTask]:
    with self._lock:
      goal = self._goals.get(goal_id)
      if goal is None:
        raise KeyError(f"Unknown goal id: {goal_id}")

      selected_phases = phases or [
        ("Analyze Goal", {"analysis", "planning"}),
        ("Execute Work", {"execution"}),
        ("Verify Outcome", {"validation", "reporting"}),
      ]

      created: list[PlannedTask] = []
      previous_task_id: str | None = None
      for index, (phase_name, capabilities) in enumerate(selected_phases, start=1):
        task = PlannedTask(
          task_id=f"task-{uuid4()}",
          goal_id=goal.goal_id,
          title=f"{goal.title}: {phase_name}",
          description=f"{phase_name} for goal '{goal.title}'.",
          required_capabilities=set(capabilities),
          estimated_effort=max(1, index),
          priority=max(1, 10 - index),
          dependencies={previous_task_id} if previous_task_id else set(),
          metadata={"phase_index": index},
        )
        created.append(task)
        previous_task_id = task.task_id

      self._tasks_by_goal[goal.goal_id] = created
      return created

  def get_goal_tasks(self, goal_id: str) -> list[PlannedTask]:
    with self._lock:
      return list(self._tasks_by_goal.get(goal_id, []))
