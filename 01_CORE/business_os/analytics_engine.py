from __future__ import annotations


def build_analytics_snapshot(performance: dict, automation: dict, resources: dict) -> dict:
  return {
    "performance": performance,
    "automation_executed": automation.get("count_executed", 0),
    "resource_allocation": resources,
    "health": "good" if performance.get("business_performance_score", 0) >= 60 else "watch",
  }
