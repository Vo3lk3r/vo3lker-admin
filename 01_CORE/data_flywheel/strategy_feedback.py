from __future__ import annotations

import json
from pathlib import Path


def update_strategy(strategy_path: Path, insights: dict, optimizer_state: dict) -> dict:
  strategy_path.parent.mkdir(parents=True, exist_ok=True)
  strategy = {
    "mode": "balanced",
    "automation_level": 0.5,
    "focus": "reliability",
  }
  if strategy_path.exists():
    strategy.update(json.loads(strategy_path.read_text(encoding="utf-8")))

  if insights.get("pattern") == "queue_rising":
    strategy["mode"] = "throughput"
    strategy["automation_level"] = round(min(1.0, float(strategy["automation_level"]) + 0.1), 2)
    strategy["focus"] = "queue reduction"
  else:
    strategy["mode"] = "balanced"
    strategy["automation_level"] = round(max(0.3, float(strategy["automation_level"]) - 0.02), 2)
    strategy["focus"] = "quality"

  strategy["model_refresh_interval_minutes"] = optimizer_state.get("refresh_interval_minutes", 30)
  strategy_path.write_text(json.dumps(strategy, indent=2), encoding="utf-8")
  return strategy
