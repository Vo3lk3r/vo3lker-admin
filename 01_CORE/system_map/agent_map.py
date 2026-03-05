from __future__ import annotations


def map_agents(modules: list[dict]) -> dict:
  agents = []
  for m in modules:
    name = m["name"].lower()
    if "agent" in name:
      agents.append({"module": m["name"], "path": m["path"]})
  return {"agents": agents, "count": len(agents)}
