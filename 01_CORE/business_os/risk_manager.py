from __future__ import annotations


def manage_risk(performance: dict, process_state: dict) -> dict:
  score = float(performance.get("business_performance_score", 0))
  health = process_state.get("process_health", "degraded")
  risk_level = "low"
  if score < 40 or health != "good":
    risk_level = "high"
  elif score < 65:
    risk_level = "medium"
  return {"risk_level": risk_level, "requires_approval_gate": risk_level == "high"}
