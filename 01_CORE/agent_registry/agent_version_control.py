from __future__ import annotations


def control_agent_versions(catalog: dict) -> dict:
  versions = {agent["agent_id"]: agent.get("version", "1.0.0") for agent in catalog.get("agents", [])}
  latest = sorted(set(versions.values()))[-1] if versions else "0.0.0"
  return {"versions": versions, "latest_version": latest}
