from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class ScheduledTask:
  task_id: str
  priority: int
  payload: dict[str, Any] = field(default_factory=dict)
  scheduled_at: str = field(default_factory=_utc_now_iso)


class TaskScheduler:
  def schedule(self, task_id: str, payload: dict[str, Any], priority: int = 5) -> ScheduledTask:
    if not task_id.strip():
      raise ValueError("task_id is required.")
    if priority < 1 or priority > 10:
      raise ValueError("priority must be between 1 and 10.")
    return ScheduledTask(
      task_id=task_id,
      priority=priority,
      payload=dict(payload),
    )
