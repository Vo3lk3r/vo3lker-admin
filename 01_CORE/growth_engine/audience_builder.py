from __future__ import annotations


def build_audiences(traffic: dict, conversions: dict) -> dict:
  segments = []
  if traffic.get("sources", {}).get("organic", 0) > traffic.get("sources", {}).get("paid", 0):
    segments.append("seo_intent_users")
  if float(conversions.get("signup_rate", 0.0)) > 5:
    segments.append("high_intent_signups")
  if float(conversions.get("purchase_rate", 0.0)) < 2:
    segments.append("checkout_dropoff_users")
  if not segments:
    segments.append("general_audience")
  return {"segments": segments, "count": len(segments)}
