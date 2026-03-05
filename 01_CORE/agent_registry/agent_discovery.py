from __future__ import annotations


def discover_agents_by_skill(capability_state: dict, skill: str) -> dict:
  index = capability_state.get("capability_index", {})
  matches = index.get(skill, [])
  return {"skill": skill, "agents": matches, "count": len(matches)}
