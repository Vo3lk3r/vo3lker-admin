from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class RoutedContext:
  task_id: str
  agent_id: str
  goal_context: dict[str, Any] = field(default_factory=dict)
  memory_context: dict[str, Any] = field(default_factory=dict)
  policy_context: dict[str, Any] = field(default_factory=dict)
  created_at: str = field(default_factory=_utc_now_iso)


class ContextRouter:
  def __init__(self) -> None:
    self._lock = RLock()
    self._shared_memory: dict[str, dict[str, Any]] = {}
    self._task_context: dict[str, RoutedContext] = {}

  def upsert_shared_memory(self, key: str, value: dict[str, Any]) -> None:
    if not key.strip():
      raise ValueError("Memory key is required.")
    with self._lock:
      self._shared_memory[key.strip()] = dict(value)

  def route(
    self,
    task_id: str,
    agent_id: str,
    goal_context: dict[str, Any] | None = None,
    memory_keys: list[str] | None = None,
    policy_context: dict[str, Any] | None = None,
  ) -> RoutedContext:
    if not task_id.strip() or not agent_id.strip():
      raise ValueError("Task id and agent id are required.")

    with self._lock:
      memory_context: dict[str, Any] = {}
      for key in memory_keys or []:
        if key in self._shared_memory:
          memory_context[key] = self._shared_memory[key]
      routed = RoutedContext(
        task_id=task_id.strip(),
        agent_id=agent_id.strip(),
        goal_context=dict(goal_context or {}),
        memory_context=memory_context,
        policy_context=dict(policy_context or {}),
      )
      self._task_context[routed.task_id] = routed
      return routed

  def get_task_context(self, task_id: str) -> RoutedContext:
    with self._lock:
      context = self._task_context.get(task_id)
      if context is None:
        raise KeyError(f"No context routed for task: {task_id}")
      return context
