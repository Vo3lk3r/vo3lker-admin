from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from task_decomposer import DecomposedTask


@dataclass(slots=True)
class SubTask:
  subtask_id: str
  parent_task_id: str
  title: str
  checklist: list[str] = field(default_factory=list)
  metadata: dict[str, Any] = field(default_factory=dict)


class SubPlanner:
  def create_subplans(self, tasks: list[DecomposedTask]) -> dict[str, list[SubTask]]:
    plan: dict[str, list[SubTask]] = {}
    for task in tasks:
      checklist = [
        "prepare_context",
        "execute_step",
        "capture_output",
      ]
      rows = [
        SubTask(
          subtask_id=f"sub-{uuid4()}",
          parent_task_id=task.task_id,
          title=f"{task.title} :: {step}",
          checklist=[step],
          metadata={"task_priority": task.priority},
        )
        for step in checklist
      ]
      plan[task.task_id] = rows
    return plan
