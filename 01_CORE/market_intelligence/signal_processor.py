from __future__ import annotations


def process_signals(trends: dict, competitors: dict, demand: dict, pricing: dict) -> dict:
  base = float(trends.get("momentum_score", 0.0))
  if competitors.get("risk_level") == "high":
    base -= 10
  if demand.get("demand_tier") == "high":
    base += 8
  if pricing.get("pricing_action") == "decrease":
    base -= 3
  signal = "neutral"
  if base >= 60:
    signal = "bullish"
  elif base <= 35:
    signal = "bearish"
  return {"composite_score": round(base, 2), "signal": signal}
