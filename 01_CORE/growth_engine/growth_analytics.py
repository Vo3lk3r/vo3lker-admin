from __future__ import annotations


def track_growth_metrics(
  traffic: dict,
  conversions: dict,
  retention: dict,
  viral: dict,
  monetization: dict,
) -> dict:
  score = 0.0
  score += min(30, traffic.get("total_sessions", 0) / 120)
  score += min(25, conversions.get("signup_rate", 0.0) * 2.5)
  score += min(20, conversions.get("purchase_rate", 0.0) * 6)
  score += min(15, float(retention.get("retention_30d", 0.0)) / 3)
  score += min(10, float(viral.get("k_factor", 0.0)) * 50)
  score = round(score, 2)
  return {
    "growth_score": score,
    "arpu": monetization.get("arpu", 0.0),
    "traffic_quality": traffic.get("traffic_quality", "unknown"),
    "retention_30d": retention.get("retention_30d", 0.0),
  }
