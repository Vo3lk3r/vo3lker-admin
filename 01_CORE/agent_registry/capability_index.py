from __future__ import annotations


def index_agent_capabilities(catalog: dict) -> dict:
  index: dict[str, list[str]] = {}
  for agent in catalog.get("agents", []):
    for skill in agent.get("skills", []):
      index.setdefault(skill, []).append(agent["agent_id"])
  return {"capability_index": index, "capability_count": len(index)}
