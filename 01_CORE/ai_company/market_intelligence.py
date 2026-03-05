from __future__ import annotations

import json
from pathlib import Path


def analyze_markets(workspace_root: Path) -> dict:
  path = workspace_root / "01_CORE" / "strategy" / "market_feed.json"
  if not path.exists():
    return {"status": "missing", "signal": {"signal": "neutral"}}
  try:
    return json.loads(path.read_text(encoding="utf-8"))
  except json.JSONDecodeError:
    return {"status": "invalid", "signal": {"signal": "neutral"}}
