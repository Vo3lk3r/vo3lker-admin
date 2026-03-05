from __future__ import annotations

import json
from pathlib import Path


def run_feedback_loops(workspace_root: Path) -> dict:
  flywheel_state = workspace_root / "01_CORE" / "data_flywheel" / "data" / "model_state.json"
  if not flywheel_state.exists():
    return {"status": "missing", "learning_rate": 0.0, "refresh_interval_minutes": None}
  try:
    data = json.loads(flywheel_state.read_text(encoding="utf-8"))
  except json.JSONDecodeError:
    return {"status": "invalid", "learning_rate": 0.0, "refresh_interval_minutes": None}
  return {
    "status": "ok",
    "learning_rate": data.get("learning_rate", 0.0),
    "refresh_interval_minutes": data.get("refresh_interval_minutes"),
    "last_action": data.get("last_action"),
  }
