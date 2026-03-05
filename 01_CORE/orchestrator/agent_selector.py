from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock


@dataclass(slots=True)
class AgentProfile:
  agent_id: str
  capabilities: set[str] = field(default_factory=set)
  reliability: float = 0.5
  available: bool = True
  max_parallel_tasks: int = 1
  active_tasks: int = 0


@dataclass(slots=True)
class SelectionDecision:
  agent_id: str
  score: float
  matched_capabilities: set[str]
  reasons: list[str] = field(default_factory=list)


class AgentSelector:
  def __init__(self) -> None:
    self._lock = RLock()
    self._agents: dict[str, AgentProfile] = {}

  def register_agent(self, profile: AgentProfile) -> AgentProfile:
    if not profile.agent_id.strip():
      raise ValueError("Agent id is required.")
    if profile.reliability < 0 or profile.reliability > 1:
      raise ValueError("Reliability must be between 0 and 1.")
    with self._lock:
      self._agents[profile.agent_id] = profile
    return profile

  def set_availability(self, agent_id: str, available: bool) -> None:
    with self._lock:
      profile = self._agents.get(agent_id)
      if profile is None:
        raise KeyError(f"Unknown agent id: {agent_id}")
      profile.available = available

  def select_agent(self, required_capabilities: set[str]) -> SelectionDecision:
    with self._lock:
      candidates: list[SelectionDecision] = []
      for profile in self._agents.values():
        if not profile.available:
          continue
        if profile.active_tasks >= profile.max_parallel_tasks:
          continue

        matched = required_capabilities.intersection(profile.capabilities)
        if required_capabilities and not matched:
          continue

        coverage = 1.0 if not required_capabilities else len(matched) / len(required_capabilities)
        load_factor = 1.0 - (profile.active_tasks / max(1, profile.max_parallel_tasks))
        score = round((0.5 * coverage) + (0.35 * profile.reliability) + (0.15 * load_factor), 4)
        candidates.append(
          SelectionDecision(
            agent_id=profile.agent_id,
            score=score,
            matched_capabilities=matched,
            reasons=[
              f"coverage={coverage:.2f}",
              f"reliability={profile.reliability:.2f}",
              f"load_factor={load_factor:.2f}",
            ],
          )
        )

      if not candidates:
        raise RuntimeError("No eligible agent found for required capabilities.")
      candidates.sort(key=lambda d: d.score, reverse=True)
      return candidates[0]

  def reserve_agent_slot(self, agent_id: str) -> None:
    with self._lock:
      profile = self._agents.get(agent_id)
      if profile is None:
        raise KeyError(f"Unknown agent id: {agent_id}")
      if not profile.available or profile.active_tasks >= profile.max_parallel_tasks:
        raise RuntimeError(f"Agent unavailable: {agent_id}")
      profile.active_tasks += 1

  def release_agent_slot(self, agent_id: str) -> None:
    with self._lock:
      profile = self._agents.get(agent_id)
      if profile is None:
        raise KeyError(f"Unknown agent id: {agent_id}")
      profile.active_tasks = max(0, profile.active_tasks - 1)


def select_agents(task_state: dict) -> dict:
  selected = []
  for task in task_state.get("tasks", []):
    name = task.get("name", "")
    if "implement" in name or "build" in name:
      agent = "executor"
    elif "validate" in name or "analyze" in name or "findings" in name:
      agent = "verifier"
    elif "optimiz" in name:
      agent = "optimizer"
    else:
      agent = "planner"
    selected.append({**task, "agent": agent})
  return {"tasks": selected, "count": len(selected)}
