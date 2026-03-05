from __future__ import annotations


def route_tasks_to_agents(skill_request: str, capability_state: dict, health_state: dict) -> dict:
  available = {x["agent_id"] for x in health_state.get("statuses", []) if x.get("health") == "healthy"}
  matches = capability_state.get("capability_index", {}).get(skill_request, [])
  routed = [agent for agent in matches if agent in available]
  chosen = routed[0] if routed else None
  return {"skill_request": skill_request, "candidates": routed, "selected_agent": chosen}
