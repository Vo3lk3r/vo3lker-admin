from __future__ import annotations


def analyze_competitors(data: dict) -> dict:
  pressure = int(data.get("competition_index", 0))
  risk = "low"
  if pressure >= 70:
    risk = "high"
  elif pressure >= 50:
    risk = "medium"

  return {
    "competition_index": pressure,
    "risk_level": risk,
    "recommended_posture": "differentiate" if risk != "low" else "maintain",
  }
