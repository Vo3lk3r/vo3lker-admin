from __future__ import annotations

import json
from pathlib import Path


def optimize_models(state_path: Path, insights: dict) -> dict:
  state_path.parent.mkdir(parents=True, exist_ok=True)
  state = {
    "learning_rate": 0.1,
    "refresh_interval_minutes": 30,
    "last_action": "initialized",
  }
  if state_path.exists():
    state.update(json.loads(state_path.read_text(encoding="utf-8")))

  if insights.get("pattern") == "queue_rising":
    state["refresh_interval_minutes"] = max(5, int(state["refresh_interval_minutes"]) - 5)
    state["learning_rate"] = round(min(0.5, float(state["learning_rate"]) + 0.02), 3)
    state["last_action"] = "accelerated"
  else:
    state["refresh_interval_minutes"] = min(60, int(state["refresh_interval_minutes"]) + 1)
    state["learning_rate"] = round(max(0.05, float(state["learning_rate"]) - 0.005), 3)
    state["last_action"] = "stabilized"

  state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
  return state
