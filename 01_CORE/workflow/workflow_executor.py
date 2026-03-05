from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
from threading import RLock
from typing import Any, Callable


StepHandler = Callable[[str, dict[str, Any]], dict[str, Any]]


class WorkflowExecutor:
  def __init__(self, max_workers: int = 4) -> None:
    self._lock = RLock()
    self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="vo3lkr-workflow")
    self._handlers: dict[str, StepHandler] = {}

  def register_handler(self, task_type: str, handler: StepHandler) -> None:
    if not task_type.strip():
      raise ValueError("task_type is required.")
    with self._lock:
      self._handlers[task_type] = handler

  def execute_steps_parallel(self, steps: list[dict[str, Any]]) -> dict[str, Future[dict[str, Any]]]:
    futures: dict[str, Future[dict[str, Any]]] = {}
    with self._lock:
      handlers = dict(self._handlers)
    for step in steps:
      step_id = str(step["step_id"])
      task_type = str(step.get("task_type", "default"))
      handler = handlers.get(task_type)
      if handler is None:
        raise KeyError(f"No handler for task_type={task_type}")
      payload = dict(step.get("payload", {}))
      futures[step_id] = self._executor.submit(handler, step_id, payload)
    return futures

  def shutdown(self) -> None:
    self._executor.shutdown(wait=True)
