from __future__ import annotations


def optimize_funnels(traffic: dict, conversions: dict) -> dict:
  source = traffic.get("sources", {})
  top_source = max(source, key=source.get) if source else "organic"
  signup_rate = float(conversions.get("signup_rate", 0.0))
  purchase_rate = float(conversions.get("purchase_rate", 0.0))
  bottleneck = "activation"
  if signup_rate < 4:
    bottleneck = "acquisition_to_signup"
  elif purchase_rate < 1.5:
    bottleneck = "signup_to_purchase"
  return {
    "top_source": top_source,
    "bottleneck": bottleneck,
    "funnel_health": "good" if purchase_rate >= 2 else "watch",
  }
