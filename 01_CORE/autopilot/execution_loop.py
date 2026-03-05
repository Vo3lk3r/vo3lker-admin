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
class ExecutionResult:
  execution_id: str
  task_id: str
  agent_id: str
  status: str
  result: dict[str, Any] = field(default_factory=dict)
  error: str | None = None
  started_at: str = field(default_factory=_utc_now_iso)
  finished_at: str | None = None


class ExecutionLoop:
  def __init__(self, max_workers: int = 4) -> None:
    self._lock = RLock()
    self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="vo3lkr-autopilot")
    self._handlers: dict[str, TaskHandler] = {}

  def register_handler(self, agent_id: str, handler: TaskHandler) -> None:
    with self._lock:
      self._handlers[agent_id] = handler

  def run_task(self, task_id: str, agent_id: str, payload: dict[str, Any]) -> Future[ExecutionResult]:
    with self._lock:
      handler = self._handlers.get(agent_id)
      if handler is None:
        raise KeyError(f"No handler registered for {agent_id}")
      return self._executor.submit(self._execute, task_id, agent_id, handler, dict(payload))

  def shutdown(self) -> None:
    self._executor.shutdown(wait=True)

  def _execute(
    self,
    task_id: str,
    agent_id: str,
    handler: TaskHandler,
    payload: dict[str, Any],
  ) -> ExecutionResult:
    result = ExecutionResult(
      execution_id=f"exec-{uuid4()}",
      task_id=task_id,
      agent_id=agent_id,
      status="running",
    )
    try:
      output = handler(task_id, payload)
      result.status = "completed"
      result.result = dict(output or {})
      result.finished_at = _utc_now_iso()
      return result
    except Exception as exc:
      result.status = "failed"
      result.error = str(exc)
      result.finished_at = _utc_now_iso()
      return result
