from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class ScheduledTask:
  task_id: str
  priority: int
  payload: dict[str, Any] = field(default_factory=dict)
  status: str = "queued"
  created_at: str = field(default_factory=_utc_now_iso)


class PriorityScheduler:
  def __init__(self) -> None:
    self._lock = RLock()
    self._heap: list[tuple[int, int, str]] = []
    self._tasks: dict[str, ScheduledTask] = {}
    self._seq = 0

  def enqueue(self, payload: dict[str, Any], priority: int = 5, task_id: str | None = None) -> ScheduledTask:
    if priority < 1 or priority > 10:
      raise ValueError("Priority must be between 1 and 10.")
    scheduled = ScheduledTask(task_id=task_id or f"task-{uuid4()}", priority=priority, payload=dict(payload))
    with self._lock:
      self._tasks[scheduled.task_id] = scheduled
      self._seq += 1
      heapq.heappush(self._heap, (-priority, self._seq, scheduled.task_id))
    return scheduled

  def dequeue(self) -> ScheduledTask:
    with self._lock:
      while self._heap:
        _neg_priority, _seq, task_id = heapq.heappop(self._heap)
        task = self._tasks.get(task_id)
        if task is None or task.status != "queued":
          continue
        task.status = "running"
        return task
      raise RuntimeError("Scheduler queue is empty.")

  def complete(self, task_id: str) -> ScheduledTask:
    with self._lock:
      task = self._tasks.get(task_id)
      if task is None:
        raise KeyError(f"Unknown task id: {task_id}")
      task.status = "completed"
      return task

  def fail(self, task_id: str, reason: str | None = None) -> ScheduledTask:
    with self._lock:
      task = self._tasks.get(task_id)
      if task is None:
        raise KeyError(f"Unknown task id: {task_id}")
      task.status = "failed"
      if reason:
        task.payload["failure_reason"] = reason
      return task

  def queue_size(self) -> int:
    with self._lock:
      return sum(1 for x in self._tasks.values() if x.status == "queued")
