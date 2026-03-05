from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4


@dataclass(slots=True)
class PlannedTask:
  task_id: str
  goal_id: str
  title: str
  required_capabilities: set[str] = field(default_factory=set)
  priority: int = 5
  payload: dict[str, Any] = field(default_factory=dict)


class Planner:
  def goal_to_tasks(
    self,
    goal_id: str,
    goal_title: str,
    objective: str,
    priority: int,
  ) -> list[PlannedTask]:
    if not goal_id.strip():
      raise ValueError("goal_id is required.")
    phases = [
      ("Analyze", {"analysis"}, min(10, priority + 2)),
      ("Execute", {"execution"}, priority),
      ("Verify", {"validation"}, max(1, priority - 1)),
    ]
    tasks: list[PlannedTask] = []
    for phase, caps, phase_priority in phases:
      tasks.append(
        PlannedTask(
          task_id=f"task-{uuid4()}",
          goal_id=goal_id,
          title=f"{goal_title}: {phase}",
          required_capabilities=caps,
          priority=phase_priority,
          payload={"objective": objective, "phase": phase},
        )
      )
    return tasks
