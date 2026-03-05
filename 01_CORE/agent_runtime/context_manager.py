from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class AgentContext:
  agent_id: str
  values: dict[str, Any] = field(default_factory=dict)
  updated_at: str = field(default_factory=_utc_now_iso)


class ContextManager:
  def __init__(self) -> None:
    self._lock = RLock()
    self._contexts: dict[str, AgentContext] = {}

  def manage_context(self, agent_id: str, updates: dict[str, Any]) -> AgentContext:
    with self._lock:
      row = self._contexts.get(agent_id)
      if row is None:
        row = AgentContext(agent_id=agent_id)
        self._contexts[agent_id] = row
      row.values.update(dict(updates))
      row.updated_at = _utc_now_iso()
      return row

  def get_context(self, agent_id: str) -> AgentContext | None:
    with self._lock:
      return self._contexts.get(agent_id)
