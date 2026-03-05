from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class CapabilityMatch:
  agent_id: str
  matched_capabilities: list[str] = field(default_factory=list)
  score: float = 0.0


class AgentCapabilityMap:
  def map_capabilities(
    self,
    task_requirements: list[str],
    agents: list[dict[str, Any]],
  ) -> list[CapabilityMatch]:
    required = [x.strip().lower() for x in task_requirements if x.strip()]
    if not required:
      return []

    matches: list[CapabilityMatch] = []
    for row in agents:
      agent_id = str(row.get("agent_id", ""))
      caps = [str(x).strip().lower() for x in row.get("capabilities", [])]
      overlap = sorted(set(required).intersection(caps))
      if not overlap:
        continue
      score = len(overlap) / len(required)
      matches.append(
        CapabilityMatch(
          agent_id=agent_id,
          matched_capabilities=overlap,
          score=round(score, 4),
        )
      )
    matches.sort(key=lambda x: x.score, reverse=True)
    return matches
