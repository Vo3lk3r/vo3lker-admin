from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from task_decomposer import DecomposedTask


@dataclass(slots=True)
class AgentMatch:
  task_id: str
  agent_id: str
  score: float
  matched_capabilities: list[str] = field(default_factory=list)


class AgentMapper:
  def match_tasks_to_agents(
    self,
    tasks: list[DecomposedTask],
    agents: list[dict[str, Any]],
  ) -> list[AgentMatch]:
    matches: list[AgentMatch] = []
    for task in tasks:
      best: AgentMatch | None = None
      task_caps = {x.lower() for x in task.capabilities}
      for agent in agents:
        agent_id = str(agent.get("agent_id", ""))
        agent_caps = {str(x).lower() for x in agent.get("capabilities", [])}
        overlap = sorted(task_caps.intersection(agent_caps))
        if not overlap:
          continue
        score = len(overlap) / max(1, len(task_caps))
        candidate = AgentMatch(
          task_id=task.task_id,
          agent_id=agent_id,
          score=round(score, 4),
          matched_capabilities=overlap,
        )
        if best is None or candidate.score > best.score:
          best = candidate
      if best is not None:
        matches.append(best)
    return matches
