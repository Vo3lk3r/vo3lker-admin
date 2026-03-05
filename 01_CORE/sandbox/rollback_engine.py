from __future__ import annotations

import json
from pathlib import Path


def create_state_snapshot(state_path: Path, payload: dict) -> Path:
  state_path.parent.mkdir(parents=True, exist_ok=True)
  state_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  return state_path


def restore_system_state(state_path: Path) -> dict:
  if not state_path.exists():
    return {"restored": False, "reason": "snapshot_missing"}
  data = json.loads(state_path.read_text(encoding="utf-8"))
  return {"restored": True, "snapshot": data}
