from __future__ import annotations


def register_agents(seed_agents: list[dict] | None = None) -> dict:
  agents = seed_agents or [
    {"agent_id": "agent_planner", "skills": ["planning", "analysis"], "version": "1.0.0"},
    {"agent_id": "agent_executor", "skills": ["execution", "automation"], "version": "1.0.0"},
    {"agent_id": "agent_verifier", "skills": ["validation", "testing"], "version": "1.0.0"},
  ]
  return {"agents": agents, "count": len(agents)}
