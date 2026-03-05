from __future__ import annotations


def analyze_traffic(raw: dict) -> dict:
  total_sessions = int(raw.get("sessions", 0))
  organic = int(raw.get("organic_sessions", 0))
  paid = int(raw.get("paid_sessions", 0))
  direct = max(0, total_sessions - organic - paid)
  bounce_rate = round(float(raw.get("bounce_rate", 0.0)), 2)
  quality = "high" if bounce_rate < 45 else "medium" if bounce_rate < 65 else "low"
  return {
    "total_sessions": total_sessions,
    "sources": {
      "organic": organic,
      "paid": paid,
      "direct": direct,
    },
    "bounce_rate": bounce_rate,
    "traffic_quality": quality,
  }
