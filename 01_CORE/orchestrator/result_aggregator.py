from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class AggregatedResult:
  goal_id: str
  status: str
  completed_tasks: int
  failed_tasks: int
  artifacts: dict[str, Any] = field(default_factory=dict)
  summary: str = ""
  generated_at: str = field(default_factory=_utc_now_iso)


class ResultAggregator:
  def __init__(self) -> None:
    self._lock = RLock()
    self._task_outputs: dict[str, dict[str, Any]] = {}
    self._task_status: dict[str, str] = {}

  def add_result(self, task_id: str, status: str, output: dict[str, Any] | None = None) -> None:
    if not task_id.strip():
      raise ValueError("Task id is required.")
    with self._lock:
      self._task_status[task_id] = status
      self._task_outputs[task_id] = dict(output or {})

  def aggregate(self, goal_id: str) -> AggregatedResult:
    with self._lock:
      counter = Counter(self._task_status.values())
      completed = counter.get("completed", 0)
      failed = counter.get("failed", 0)
      status = "failed" if failed > 0 else "completed"

      artifacts: dict[str, Any] = {}
      for task_id, payload in self._task_outputs.items():
        artifacts[task_id] = payload.get("artifact", payload)

      summary = (
        f"Goal {goal_id} status={status}, completed_tasks={completed}, "
        f"failed_tasks={failed}, total_tasks={len(self._task_status)}"
      )
      return AggregatedResult(
        goal_id=goal_id,
        status=status,
        completed_tasks=completed,
        failed_tasks=failed,
        artifacts=artifacts,
        summary=summary,
      )
