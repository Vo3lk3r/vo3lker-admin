from __future__ import annotations

import json
from pathlib import Path


def generate_revenue_streams(workspace_root: Path) -> dict:
  # Prefer dedicated money system feed, fallback to revenue feed.
  money_path = workspace_root / "01_CORE" / "strategy" / "money_system_feed.json"
  revenue_path = workspace_root / "01_CORE" / "strategy" / "revenue_feed.json"
  path = money_path if money_path.exists() else revenue_path
  if not path.exists():
    return {"status": "missing", "revenue": {"total_revenue": 0}}
  try:
    return json.loads(path.read_text(encoding="utf-8"))
  except json.JSONDecodeError:
    return {"status": "invalid", "revenue": {"total_revenue": 0}}
