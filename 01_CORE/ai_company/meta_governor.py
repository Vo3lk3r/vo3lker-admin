from __future__ import annotations


def govern_company(strategy: dict, economy: dict, flywheel: dict) -> dict:
  risk = "low"
  if strategy.get("focus") == "stabilize":
    risk = "medium"
  if economy.get("profit_efficiency_percent", 0) < 20:
    risk = "high"
  return {
    "risk_level": risk,
    "approved_next_cycle": risk != "high",
    "governance_note": f"focus={strategy.get('focus')} flywheel={flywheel.get('status', 'unknown')}",
  }
