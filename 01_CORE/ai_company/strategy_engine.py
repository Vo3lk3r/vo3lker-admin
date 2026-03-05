from __future__ import annotations


def improve_strategies_automatically(vision: dict, market: dict, growth: dict, revenue: dict) -> dict:
  selected = vision.get("selected_idea", {}).get("name", "AI business")
  growth_score = float(growth.get("analytics", {}).get("growth_score", 0.0))
  revenue_total = float(revenue.get("revenue", {}).get("total_revenue", 0.0))
  market_signal = market.get("signal", {}).get("signal", "neutral")

  focus = "scale"
  if growth_score < 60 or market_signal == "bearish":
    focus = "stabilize"

  priorities = [
    f"double down on {selected}",
    "tighten distribution and conversion loops",
    "increase retention-driven monetization",
  ]
  if focus == "stabilize":
    priorities.insert(0, "reduce risk and improve process quality")

  return {
    "focus": focus,
    "priorities": priorities,
    "current_growth_score": growth_score,
    "current_revenue_total": revenue_total,
  }
