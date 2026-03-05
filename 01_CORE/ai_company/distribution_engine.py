from __future__ import annotations

import json
from pathlib import Path


def automate_distribution(workspace_root: Path) -> dict:
  path = workspace_root / "01_CORE" / "strategy" / "distribution_feed.json"
  if not path.exists():
    return {"status": "missing", "analytics": {"throughput_score": 0}}
  try:
    return json.loads(path.read_text(encoding="utf-8"))
  except json.JSONDecodeError:
    return {"status": "invalid", "analytics": {"throughput_score": 0}}
