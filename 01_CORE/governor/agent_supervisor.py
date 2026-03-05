from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class AgentAudit:
  agent_id: str
  health: str
  workload: float
  notes: dict[str, Any] = field(default_factory=dict)


class AgentSupervisor:
  def supervise_agents(self, agents: list[dict[str, Any]]) -> list[AgentAudit]:
    rows: list[AgentAudit] = []
    for row in agents:
      workload = float(row.get("workload", 0.0))
      health = "healthy"
      if workload > 0.9:
        health = "overloaded"
      elif workload < 0.1:
        health = "idle"
      rows.append(
        AgentAudit(
          agent_id=str(row.get("agent_id", "unknown")),
          health=health,
          workload=round(workload, 6),
          notes={k: v for k, v in row.items() if k not in {"agent_id", "workload"}},
        )
      )
    return rows
