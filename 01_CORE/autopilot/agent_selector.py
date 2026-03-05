from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock


@dataclass(slots=True)
class AgentProfile:
  agent_id: str
  capabilities: set[str] = field(default_factory=set)
  reliability: float = 0.7
  available: bool = True
  active_tasks: int = 0
  max_parallel_tasks: int = 1


class AgentSelector:
  def __init__(self) -> None:
    self._lock = RLock()
    self._agents: dict[str, AgentProfile] = {}

  def register(self, profile: AgentProfile) -> None:
    if not profile.agent_id.strip():
      raise ValueError("agent_id is required.")
    with self._lock:
      self._agents[profile.agent_id] = profile

  def select(self, required_capabilities: set[str]) -> AgentProfile:
    with self._lock:
      candidates: list[tuple[float, AgentProfile]] = []
      for agent in self._agents.values():
        if not agent.available or agent.active_tasks >= agent.max_parallel_tasks:
          continue
        if required_capabilities and not required_capabilities.intersection(agent.capabilities):
          continue
        coverage = 1.0 if not required_capabilities else len(required_capabilities.intersection(agent.capabilities)) / len(required_capabilities)
        load = 1.0 - (agent.active_tasks / max(1, agent.max_parallel_tasks))
        score = (0.6 * coverage) + (0.3 * agent.reliability) + (0.1 * load)
        candidates.append((score, agent))
      if not candidates:
        raise RuntimeError("No compatible agent available.")
      candidates.sort(key=lambda x: x[0], reverse=True)
      return candidates[0][1]

  def reserve(self, agent_id: str) -> None:
    with self._lock:
      agent = self._agents.get(agent_id)
      if agent is None:
        raise KeyError(f"Unknown agent id: {agent_id}")
      agent.active_tasks += 1

  def release(self, agent_id: str) -> None:
    with self._lock:
      agent = self._agents.get(agent_id)
      if agent is None:
        raise KeyError(f"Unknown agent id: {agent_id}")
      agent.active_tasks = max(0, agent.active_tasks - 1)
