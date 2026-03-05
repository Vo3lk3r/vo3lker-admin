from __future__ import annotations


def manage_agent_permissions(catalog: dict) -> dict:
  permissions = {}
  for agent in catalog.get("agents", []):
    if "executor" in agent["agent_id"]:
      allowed = ["read", "write", "execute"]
    elif "verifier" in agent["agent_id"]:
      allowed = ["read", "validate"]
    else:
      allowed = ["read", "plan"]
    permissions[agent["agent_id"]] = allowed
  return {"permissions": permissions, "count": len(permissions)}
