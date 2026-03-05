from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class QueueTask:
  task_id: str
  priority: int
  payload: dict[str, Any] = field(default_factory=dict)
  status: str = "pending"
  enqueued_at: str = field(default_factory=_utc_now_iso)


class TaskQueue:
  def __init__(self) -> None:
    self._lock = RLock()
    self._heap: list[tuple[int, int, str]] = []
    self._tasks: dict[str, QueueTask] = {}
    self._sequence = 0

  def push(self, task_id: str, payload: dict[str, Any], priority: int = 5) -> QueueTask:
    if not task_id.strip():
      raise ValueError("task_id is required.")
    if priority < 1 or priority > 10:
      raise ValueError("priority must be between 1 and 10.")
    item = QueueTask(task_id=task_id, priority=priority, payload=dict(payload))
    with self._lock:
      self._tasks[task_id] = item
      self._sequence += 1
      heapq.heappush(self._heap, (-priority, self._sequence, task_id))
      return item

  def pop(self) -> QueueTask:
    with self._lock:
      while self._heap:
        _neg, _seq, task_id = heapq.heappop(self._heap)
        item = self._tasks.get(task_id)
        if item is None or item.status != "pending":
          continue
        item.status = "running"
        return item
      raise RuntimeError("No pending tasks in queue.")

  def mark_completed(self, task_id: str) -> QueueTask:
    with self._lock:
      item = self._tasks.get(task_id)
      if item is None:
        raise KeyError(f"Unknown task: {task_id}")
      item.status = "completed"
      return item

  def mark_failed(self, task_id: str, error: str | None = None) -> QueueTask:
    with self._lock:
      item = self._tasks.get(task_id)
      if item is None:
        raise KeyError(f"Unknown task: {task_id}")
      item.status = "failed"
      if error:
        item.payload["error"] = error
      return item

  def pending_count(self) -> int:
    with self._lock:
      return sum(1 for x in self._tasks.values() if x.status == "pending")
