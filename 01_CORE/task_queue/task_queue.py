from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any
from uuid import uuid4

from task_monitor import TaskMonitor
from task_retry import TaskRetry
from task_scheduler import TaskScheduler
from task_store import TaskStore
from task_worker import TaskWorker


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class QueueTask:
  task_id: str
  task_type: str
  priority: int
  payload: dict[str, Any] = field(default_factory=dict)
  status: str = "pending"
  created_at: str = field(default_factory=_utc_now_iso)
  updated_at: str = field(default_factory=_utc_now_iso)


class QueueSystem:
  def __init__(self, root: str | Path) -> None:
    base = Path(root).resolve() / "01_CORE" / "task_queue"
    self._lock = RLock()
    self._heap: list[tuple[int, int, str]] = []
    self._sequence = 0
    self.store = TaskStore(base / "task_store.json")
    self.scheduler = TaskScheduler()
    self.worker_engine = TaskWorker(max_workers=4)
    self.retry_engine = TaskRetry(max_retries=2)
    self.monitor_engine = TaskMonitor(base / "queue.log")
    self._tasks = self.store.read().get("tasks", {})
    self._rebuild_heap()

  def enqueue_task(self, task_type: str, payload: dict[str, Any], priority: int = 5, task_id: str | None = None) -> QueueTask:
    item_id = task_id or f"task-{uuid4()}"
    scheduled = self.scheduler.schedule(item_id, payload, priority)
    row = QueueTask(
      task_id=scheduled.task_id,
      task_type=task_type.strip() or "default",
      priority=scheduled.priority,
      payload={"task_type": task_type.strip() or "default", **scheduled.payload},
    )
    with self._lock:
      self._tasks[row.task_id] = self._to_dict(row)
      self._sequence += 1
      heapq.heappush(self._heap, (-row.priority, self._sequence, row.task_id))
      self.store.upsert_task(row.task_id, self._tasks[row.task_id])
      self.monitor_engine.monitor("enqueue_task", {"task_id": row.task_id, "priority": row.priority, "task_type": row.task_type})
      return row

  def dequeue_task(self) -> QueueTask:
    with self._lock:
      while self._heap:
        _neg_priority, _seq, task_id = heapq.heappop(self._heap)
        row = self._tasks.get(task_id)
        if row is None:
          continue
        if row.get("status") != "pending":
          continue
        row["status"] = "running"
        row["updated_at"] = _utc_now_iso()
        self.store.upsert_task(task_id, row)
        self.monitor_engine.monitor("dequeue_task", {"task_id": task_id})
        return self._from_dict(row)
      raise RuntimeError("No pending tasks available.")

  def run_once(self) -> dict[str, Any]:
    task = self.dequeue_task()
    try:
      future = self.worker_engine.worker(task.task_id, task.payload)
      result = future.result()
      if result.status == "completed":
        self._mark_completed(task.task_id, result.result)
        return {"ok": True, "task_id": task.task_id, "status": "completed", "result": result.result}
      decision = self.retry_engine.retry(task.task_id, result.error or "execution_failed")
      if decision.action == "retry":
        self._requeue(task.task_id)
      else:
        self._mark_failed(task.task_id, result.error or "execution_failed")
      return {
        "ok": False,
        "task_id": task.task_id,
        "status": decision.action,
        "error": result.error,
        "attempt": decision.attempt,
      }
    except Exception as exc:
      decision = self.retry_engine.retry(task.task_id, str(exc))
      if decision.action == "retry":
        self._requeue(task.task_id)
      else:
        self._mark_failed(task.task_id, str(exc))
      return {"ok": False, "task_id": task.task_id, "status": decision.action, "error": str(exc), "attempt": decision.attempt}

  def monitor(self) -> dict[str, int]:
    with self._lock:
      return self.monitor_engine.queue_status(self._tasks)

  def register_worker(self, task_type: str, handler) -> None:
    self.worker_engine.register_handler(task_type, handler)

  def shutdown(self) -> None:
    self.worker_engine.shutdown()
    self.monitor_engine.monitor("shutdown", {})

  def _rebuild_heap(self) -> None:
    for task_id, row in self._tasks.items():
      if row.get("status") == "pending":
        self._sequence += 1
        heapq.heappush(self._heap, (-int(row.get("priority", 5)), self._sequence, task_id))

  def _mark_completed(self, task_id: str, result: dict[str, Any]) -> None:
    with self._lock:
      row = self._tasks.get(task_id)
      if row is None:
        return
      row["status"] = "completed"
      row["result"] = dict(result)
      row["updated_at"] = _utc_now_iso()
      self.store.upsert_task(task_id, row)
      self.monitor_engine.monitor("task_completed", {"task_id": task_id})

  def _mark_failed(self, task_id: str, error: str) -> None:
    with self._lock:
      row = self._tasks.get(task_id)
      if row is None:
        return
      row["status"] = "failed"
      row["error"] = error
      row["updated_at"] = _utc_now_iso()
      self.store.upsert_task(task_id, row)
      self.monitor_engine.monitor("task_failed", {"task_id": task_id, "error": error})

  def _requeue(self, task_id: str) -> None:
    with self._lock:
      row = self._tasks.get(task_id)
      if row is None:
        return
      row["status"] = "pending"
      row["updated_at"] = _utc_now_iso()
      self._sequence += 1
      heapq.heappush(self._heap, (-int(row.get("priority", 5)), self._sequence, task_id))
      self.store.upsert_task(task_id, row)
      self.monitor_engine.monitor("task_requeued", {"task_id": task_id})

  def _to_dict(self, task: QueueTask) -> dict[str, Any]:
    return {
      "task_id": task.task_id,
      "task_type": task.task_type,
      "priority": task.priority,
      "payload": dict(task.payload),
      "status": task.status,
      "created_at": task.created_at,
      "updated_at": task.updated_at,
    }

  def _from_dict(self, row: dict[str, Any]) -> QueueTask:
    return QueueTask(
      task_id=str(row.get("task_id", "")),
      task_type=str(row.get("task_type", "default")),
      priority=int(row.get("priority", 5)),
      payload=dict(row.get("payload", {})),
      status=str(row.get("status", "pending")),
      created_at=str(row.get("created_at", _utc_now_iso())),
      updated_at=str(row.get("updated_at", _utc_now_iso())),
    )
