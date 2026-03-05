from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any, Callable
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


TaskHandler = Callable[[str, dict[str, Any]], dict[str, Any]]


@dataclass(slots=True)
class ExecutionRecord:
  execution_id: str
  task_id: str
  agent_id: str
  status: str = "queued"
  started_at: str | None = None
  finished_at: str | None = None
  result: dict[str, Any] = field(default_factory=dict)
  error: str | None = None


class ExecutionManager:
  def __init__(self, max_workers: int = 4) -> None:
    if max_workers <= 0:
      raise ValueError("max_workers must be greater than zero.")
    self._lock = RLock()
    self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="vo3lkr-orch")
    self._handlers: dict[str, TaskHandler] = {}
    self._records: dict[str, ExecutionRecord] = {}

  def register_agent_handler(self, agent_id: str, handler: TaskHandler) -> None:
    if not agent_id.strip():
      raise ValueError("Agent id is required.")
    with self._lock:
      self._handlers[agent_id] = handler

  def spawn(
    self,
    task_id: str,
    agent_id: str,
    context: dict[str, Any] | None = None,
  ) -> tuple[ExecutionRecord, Future[ExecutionRecord]]:
    with self._lock:
      handler = self._handlers.get(agent_id)
      if handler is None:
        raise KeyError(f"No handler registered for agent: {agent_id}")
      record = ExecutionRecord(
        execution_id=f"exec-{uuid4()}",
        task_id=task_id,
        agent_id=agent_id,
      )
      self._records[record.execution_id] = record
      future: Future[ExecutionRecord] = self._executor.submit(
        self._run_execution, record.execution_id, handler, dict(context or {})
      )
      return record, future

  def get_record(self, execution_id: str) -> ExecutionRecord:
    with self._lock:
      record = self._records.get(execution_id)
      if record is None:
        raise KeyError(f"Unknown execution id: {execution_id}")
      return record

  def shutdown(self, wait: bool = True) -> None:
    self._executor.shutdown(wait=wait)

  def _run_execution(
    self,
    execution_id: str,
    handler: TaskHandler,
    context: dict[str, Any],
  ) -> ExecutionRecord:
    with self._lock:
      record = self._records[execution_id]
      record.status = "running"
      record.started_at = _utc_now_iso()
    try:
      result = handler(record.task_id, context)
      with self._lock:
        record.status = "completed"
        record.result = dict(result or {})
        record.finished_at = _utc_now_iso()
        return record
    except Exception as exc:
      with self._lock:
        record.status = "failed"
        record.error = str(exc)
        record.finished_at = _utc_now_iso()
        return record
