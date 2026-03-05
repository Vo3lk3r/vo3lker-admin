from __future__ import annotations


def optimize_monetization(raw: dict, conversions: dict) -> dict:
  arpu = float(raw.get("arpu", 0.0))
  purchase_rate = float(conversions.get("purchase_rate", 0.0))
  move = "hold"
  if purchase_rate >= 2.5 and arpu < 60:
    move = "upsell expansion"
  elif purchase_rate < 1.5:
    move = "pricing friction reduction"
  return {"arpu": arpu, "monetization_move": move}
