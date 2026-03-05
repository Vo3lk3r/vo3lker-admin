from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class AgentStatusEvent:
  agent_id: str
  status: str
  source: str = "runtime"
  time: str = field(default_factory=_utc_now_iso)


class AgentStatusMonitor:
  def __init__(self) -> None:
    self._lock = RLock()
    self._events: list[AgentStatusEvent] = []
    self._latest: dict[str, AgentStatusEvent] = {}

  def update_status(self, agent_id: str, status: str, source: str = "runtime") -> AgentStatusEvent:
    if not agent_id.strip() or not status.strip():
      raise ValueError("agent_id and status are required.")
    event = AgentStatusEvent(agent_id=agent_id.strip(), status=status.strip(), source=source.strip() or "runtime")
    with self._lock:
      self._events.append(event)
      self._latest[event.agent_id] = event
      return event

  def get_status(self, agent_id: str) -> AgentStatusEvent | None:
    with self._lock:
      return self._latest.get(agent_id)

  def all_status(self) -> dict[str, str]:
    with self._lock:
      return {agent_id: event.status for agent_id, event in self._latest.items()}

  def history(self, limit: int = 100) -> list[AgentStatusEvent]:
    with self._lock:
      return self._events[-limit:]
