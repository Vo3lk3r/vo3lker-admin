from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class AgentProcess:
  agent_id: str
  profile: dict[str, Any] = field(default_factory=dict)
  status: str = "loaded"
  created_at: str = field(default_factory=_utc_now_iso)
  updated_at: str = field(default_factory=_utc_now_iso)


class AgentLifecycle:
  def __init__(self) -> None:
    self._lock = RLock()
    self._agents: dict[str, AgentProcess] = {}

  def load_agents(self, agent_definitions: list[dict[str, Any]]) -> list[AgentProcess]:
    loaded: list[AgentProcess] = []
    with self._lock:
      for row in agent_definitions:
        agent_id = str(row.get("agent_id", "")).strip()
        if not agent_id:
          continue
        proc = AgentProcess(agent_id=agent_id, profile=dict(row), status="loaded")
        self._agents[agent_id] = proc
        loaded.append(proc)
    return loaded

  def manage_lifecycle(self, agent_id: str, action: str) -> AgentProcess:
    with self._lock:
      proc = self._agents.get(agent_id)
      if proc is None:
        raise KeyError(f"Unknown agent id: {agent_id}")
      action_l = action.strip().lower()
      if action_l == "start":
        proc.status = "running"
      elif action_l == "stop":
        proc.status = "stopped"
      elif action_l == "pause":
        proc.status = "paused"
      else:
        raise ValueError(f"Unsupported lifecycle action: {action}")
      proc.updated_at = _utc_now_iso()
      return proc

  def list_agents(self) -> list[AgentProcess]:
    with self._lock:
      return list(self._agents.values())
