from __future__ import annotations


def analyze_demand(data: dict) -> dict:
  demand_idx = int(data.get("demand_proxy_index", 0))
  tier = "moderate"
  if demand_idx >= 70:
    tier = "high"
  elif demand_idx <= 40:
    tier = "low"
  return {"demand_index": demand_idx, "demand_tier": tier}
