from __future__ import annotations

import json
from pathlib import Path


def optimize_growth(workspace_root: Path) -> dict:
  path = workspace_root / "01_CORE" / "strategy" / "growth_feed.json"
  if not path.exists():
    return {"status": "missing", "analytics": {"growth_score": 0}}
  try:
    return json.loads(path.read_text(encoding="utf-8"))
  except json.JSONDecodeError:
    return {"status": "invalid", "analytics": {"growth_score": 0}}
