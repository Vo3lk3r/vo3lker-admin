from __future__ import annotations


def detect_patterns(cleaned: dict, indexed: dict) -> dict:
  latest = cleaned
  pressure = latest.get("queue_items", 0)
  module_count = latest.get("python_modules", 0)
  quality = latest.get("signal_quality", "low")
  trend = "stable"
  if pressure > 25:
    trend = "queue_rising"
  elif pressure == 0:
    trend = "queue_clear"

  return {
    "pattern": trend,
    "system_density": "high" if module_count > 100 else "normal",
    "signal_quality": quality,
    "recommendation": "increase automation cadence" if trend == "queue_rising" else "maintain cadence",
    "samples_today": indexed.get("by_day", {}).get((latest.get("timestamp") or "x").split("T")[0], 0),
  }
