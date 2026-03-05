from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class TaskContext:
  task_id: str
  goal_id: str | None = None
  agent_id: str | None = None
  state: str = "created"
  variables: dict[str, Any] = field(default_factory=dict)
  updated_at: str = field(default_factory=_utc_now_iso)


class ContextManager:
  def __init__(self) -> None:
    self._lock = RLock()
    self._contexts: dict[str, TaskContext] = {}

  def create_context(
    self,
    task_id: str,
    goal_id: str | None = None,
    agent_id: str | None = None,
    variables: dict[str, Any] | None = None,
  ) -> TaskContext:
    if not task_id.strip():
      raise ValueError("Task id is required.")
    context = TaskContext(
      task_id=task_id.strip(),
      goal_id=goal_id,
      agent_id=agent_id,
      variables=dict(variables or {}),
    )
    with self._lock:
      self._contexts[context.task_id] = context
      return context

  def get_context(self, task_id: str) -> TaskContext:
    with self._lock:
      context = self._contexts.get(task_id)
      if context is None:
        raise KeyError(f"Unknown task context: {task_id}")
      return context

  def update_state(self, task_id: str, state: str) -> TaskContext:
    with self._lock:
      context = self.get_context(task_id)
      context.state = state
      context.updated_at = _utc_now_iso()
      return context

  def patch_variables(self, task_id: str, updates: dict[str, Any]) -> TaskContext:
    with self._lock:
      context = self.get_context(task_id)
      context.variables.update(updates)
      context.updated_at = _utc_now_iso()
      return context
