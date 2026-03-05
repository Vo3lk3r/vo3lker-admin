from __future__ import annotations


def monitor_agent_status(lifecycle: dict) -> dict:
  statuses = []
  for entry in lifecycle.get("lifecycle", []):
    statuses.append({"agent_id": entry["agent_id"], "health": "healthy", "state": entry["state"]})
  return {"statuses": statuses, "healthy_count": len(statuses)}
