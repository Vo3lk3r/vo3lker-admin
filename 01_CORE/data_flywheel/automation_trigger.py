from __future__ import annotations

import datetime as dt
import json
from pathlib import Path


def trigger_automations(trigger_path: Path, insights: dict, strategy: dict) -> dict:
  trigger_path.parent.mkdir(parents=True, exist_ok=True)
  actions: list[str] = []
  if insights.get("pattern") == "queue_rising":
    actions.append("run_queue_worker")
    actions.append("run_healthcheck")
  else:
    actions.append("refresh_dashboard")

  if strategy.get("automation_level", 0) > 0.7:
    actions.append("schedule_additional_cycle")

  payload = {
    "timestamp": dt.datetime.now(dt.UTC).isoformat(),
    "actions": actions,
    "reason": insights.get("recommendation", "maintain cadence"),
  }
  trigger_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  return payload
