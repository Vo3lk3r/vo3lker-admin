from __future__ import annotations

import datetime as dt


def manage_agent_lifecycle(catalog: dict) -> dict:
  lifecycle = []
  for agent in catalog.get("agents", []):
    lifecycle.append(
      {
        "agent_id": agent["agent_id"],
        "state": "active",
        "last_transition": dt.datetime.now(dt.UTC).isoformat(),
      }
    )
  return {"lifecycle": lifecycle, "count": len(lifecycle)}
