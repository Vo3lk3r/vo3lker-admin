from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class CoordinationPlan:
  initiative_id: str
  assignments: list[dict[str, Any]] = field(default_factory=list)


class AgentCoordinator:
  def coordinate_agents(self, initiative_id: str, available_agents: list[dict[str, Any]], workflow_steps: list[str]) -> CoordinationPlan:
    if not available_agents:
      return CoordinationPlan(initiative_id=initiative_id, assignments=[])
    assignments: list[dict[str, Any]] = []
    for index, step in enumerate(workflow_steps):
      agent = available_agents[index % len(available_agents)]
      assignments.append({"step": step, "agent_id": agent.get("agent_id", "unknown")})
    return CoordinationPlan(initiative_id=initiative_id, assignments=assignments)
