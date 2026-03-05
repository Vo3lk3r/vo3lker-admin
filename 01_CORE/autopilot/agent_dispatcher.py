from __future__ import annotations


def dispatch_agents(workflow: dict) -> dict:
  dispatched = []
  for step in workflow.get("steps", []):
    name = step.get("name", "").lower()
    if "validate" in name or "safety" in name:
      agent = "agent_verifier"
    elif "report" in name:
      agent = "agent_planner"
    else:
      agent = "agent_executor"
    dispatched.append({**step, "agent": agent, "dispatch_status": "assigned"})
  return {"steps": dispatched, "count": len(dispatched)}
