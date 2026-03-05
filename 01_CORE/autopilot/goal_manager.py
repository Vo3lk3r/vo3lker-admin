from __future__ import annotations

import datetime as dt


def create_goals(objective: str, autonomy_level: float = 0.7) -> dict:
  level = max(0.0, min(1.0, autonomy_level))
  goals = [
    {"id": "g1", "name": objective, "priority": 1},
    {"id": "g2", "name": "validate safety and trust checks", "priority": 1},
    {"id": "g3", "name": "report execution outcome", "priority": 2},
  ]
  return {
    "objective": objective,
    "autonomy_level": level,
    "goals": goals,
    "created_at": dt.datetime.now(dt.UTC).isoformat(),
  }
