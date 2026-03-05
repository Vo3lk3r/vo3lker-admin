from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from threading import RLock
from typing import Any


@dataclass(slots=True)
class QueueTask:
  task_id: str
  goal_id: str
  priority: int
  payload: dict[str, Any] = field(default_factory=dict)
  status: str = "pending"


class TaskQueue:
  def __init__(self) -> None:
    self._lock = RLock()
    self._heap: list[tuple[int, int, str]] = []
    self._tasks: dict[str, QueueTask] = {}
    self._seq = 0

  def enqueue(self, task: QueueTask) -> QueueTask:
    with self._lock:
      self._tasks[task.task_id] = task
      self._seq += 1
      heapq.heappush(self._heap, (-task.priority, self._seq, task.task_id))
      return task

  def dequeue(self) -> QueueTask:
    with self._lock:
      while self._heap:
        _neg, _seq, task_id = heapq.heappop(self._heap)
        item = self._tasks.get(task_id)
        if item is None or item.status != "pending":
          continue
        item.status = "running"
        return item
      raise RuntimeError("No pending tasks available.")

  def mark_completed(self, task_id: str) -> None:
    with self._lock:
      item = self._tasks.get(task_id)
      if item is None:
        raise KeyError(f"Unknown task: {task_id}")
      item.status = "completed"

  def mark_failed(self, task_id: str, error: str | None = None) -> None:
    with self._lock:
      item = self._tasks.get(task_id)
      if item is None:
        raise KeyError(f"Unknown task: {task_id}")
      item.status = "failed"
      if error:
        item.payload["error"] = error

  def pending_count(self) -> int:
    with self._lock:
      return sum(1 for x in self._tasks.values() if x.status == "pending")
