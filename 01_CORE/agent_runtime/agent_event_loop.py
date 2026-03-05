from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any, Callable
from uuid import uuid4


TaskHandler = Callable[[str, dict[str, Any]], dict[str, Any]]


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class AgentTask:
  task_id: str
  agent_id: str
  payload: dict[str, Any] = field(default_factory=dict)
  created_at: str = field(default_factory=_utc_now_iso)


class AgentEventLoop:
  def __init__(self) -> None:
    self._lock = RLock()
    self._queue: deque[AgentTask] = deque()
    self._handlers: dict[str, TaskHandler] = {}

  def register_handler(self, agent_id: str, handler: TaskHandler) -> None:
    with self._lock:
      self._handlers[agent_id] = handler

  def enqueue(self, agent_id: str, payload: dict[str, Any]) -> AgentTask:
    row = AgentTask(task_id=f"task-{uuid4()}", agent_id=agent_id, payload=dict(payload))
    with self._lock:
      self._queue.append(row)
      return row

  def execute_agent_event_loop(self, limit: int = 50) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    processed = 0
    while processed < limit:
      with self._lock:
        if not self._queue:
          break
        row = self._queue.popleft()
        handler = self._handlers.get(row.agent_id)
      if handler is None:
        out.append({"task_id": row.task_id, "agent_id": row.agent_id, "status": "failed", "error": "missing_handler"})
        processed += 1
        continue
      try:
        result = handler(row.task_id, dict(row.payload))
        out.append({"task_id": row.task_id, "agent_id": row.agent_id, "status": "completed", "result": result})
      except Exception as exc:
        out.append({"task_id": row.task_id, "agent_id": row.agent_id, "status": "failed", "error": str(exc)})
      processed += 1
    return out
