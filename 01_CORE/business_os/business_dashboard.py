from __future__ import annotations

import datetime as dt


def build_business_dashboard(
  vision: dict,
  strategies: dict,
  operations: dict,
  process_state: dict,
  performance: dict,
  risk_state: dict,
  analytics: dict,
) -> dict:
  return {
    "generated_at": dt.datetime.now(dt.UTC).isoformat(),
    "mission": vision.get("mission"),
    "ready_strategy_feeds": strategies.get("ready_feeds", 0),
    "critical_modules_online": operations.get("critical_modules_online", 0),
    "process_health": process_state.get("process_health"),
    "performance_score": performance.get("business_performance_score", 0),
    "risk_level": risk_state.get("risk_level"),
    "analytics": analytics,
  }
