from __future__ import annotations


def analyze_pricing(data: dict, demand: dict, competitors: dict) -> dict:
  price_pressure = int(data.get("price_pressure_index", 0))
  demand_tier = demand.get("demand_tier", "moderate")
  risk = competitors.get("risk_level", "medium")

  action = "hold"
  if demand_tier == "high" and risk == "low":
    action = "increase"
  elif demand_tier == "low" or price_pressure > 65:
    action = "decrease"

  return {"price_pressure_index": price_pressure, "pricing_action": action}
