from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class PlannedTask:
  task_id: str
  goal: str
  title: str
  required_capabilities: set[str] = field(default_factory=set)
  payload: dict[str, Any] = field(default_factory=dict)
  priority: int = 5
  created_at: str = field(default_factory=_utc_now_iso)


class Planner:
  def plan_goal(
    self,
    goal: str,
    capabilities: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
  ) -> list[PlannedTask]:
    if not goal.strip():
      raise ValueError("Goal is required.")
    caps = set(capabilities or ["analysis", "execution", "validation"])
    context = dict(metadata or {})
    stages = [
      ("Analyze Goal", {"analysis"}, 9),
      ("Execute Goal", {"execution"}, 7),
      ("Validate Goal", {"validation"}, 5),
    ]
    tasks: list[PlannedTask] = []
    for title, stage_caps, priority in stages:
      needed = stage_caps.intersection(caps) or stage_caps
      tasks.append(
        PlannedTask(
          task_id=f"task-{uuid4()}",
          goal=goal.strip(),
          title=f"{goal.strip()}: {title}",
          required_capabilities=needed,
          payload={"goal": goal.strip(), "stage": title, **context},
          priority=priority,
        )
      )
    return tasks
