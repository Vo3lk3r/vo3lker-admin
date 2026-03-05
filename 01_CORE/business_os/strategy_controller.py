from __future__ import annotations

import json
from pathlib import Path


def manage_strategies(workspace_root: Path) -> dict:
  strategy_dir = workspace_root / "01_CORE" / "strategy"
  feeds = {}
  for name in ("market_feed.json", "content_feed.json", "distribution_feed.json", "growth_feed.json", "revenue_feed.json"):
    path = strategy_dir / name
    if path.exists():
      try:
        feeds[name] = json.loads(path.read_text(encoding="utf-8"))
      except json.JSONDecodeError:
        feeds[name] = {"status": "invalid_json"}
    else:
      feeds[name] = {"status": "missing"}
  ready = sum(1 for v in feeds.values() if isinstance(v, dict) and v.get("status") != "missing")
  return {"feeds": feeds, "ready_feeds": ready}
