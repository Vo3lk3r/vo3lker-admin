from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class Goal:
  goal_id: str
  title: str
  objective: str
  priority: int = 5
  metadata: dict[str, Any] = field(default_factory=dict)
  created_at: str = field(default_factory=_utc_now_iso)


class GoalEngine:
  def generate_goals(self, mission: str, context: dict[str, Any] | None = None) -> list[Goal]:
    text = str(mission or "").strip()
    if not text:
      raise ValueError("mission is required")
    ctx = dict(context or {})
    seeds = [
      (f"{text}: Stabilize", "Harden system reliability", 8),
      (f"{text}: Optimize", "Improve performance and efficiency", 6),
      (f"{text}: Expand", "Create new capabilities safely", 5),
    ]
    return [
      Goal(goal_id=f"goal-{uuid4()}", title=title, objective=obj, priority=priority, metadata=ctx)
      for title, obj, priority in seeds
    ]
