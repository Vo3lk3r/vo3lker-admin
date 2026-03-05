from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from goal_parser import ParsedGoal


@dataclass(slots=True)
class DecomposedTask:
  task_id: str
  title: str
  description: str
  capabilities: set[str] = field(default_factory=set)
  priority: int = 5
  metadata: dict[str, Any] = field(default_factory=dict)


class TaskDecomposer:
  def decompose(self, goal: ParsedGoal) -> list[DecomposedTask]:
    base = goal.title.strip() or "Goal"
    stages = [
      ("Analyze Scope", {"analysis", "planning"}, 9),
      ("Execute Plan", {"execution"}, 7),
      ("Validate Outcome", {"validation", "reporting"}, 5),
    ]
    tasks: list[DecomposedTask] = []
    for title, caps, priority in stages:
      tasks.append(
        DecomposedTask(
          task_id=f"task-{uuid4()}",
          title=f"{base}: {title}",
          description=f"{title} for objective: {goal.objective}",
          capabilities=set(caps),
          priority=priority,
          metadata={"constraints": list(goal.constraints), "priorities": list(goal.priorities)},
        )
      )
    return tasks
