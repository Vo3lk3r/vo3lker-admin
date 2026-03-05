from __future__ import annotations

import datetime as dt
from pathlib import Path


def get_economy_metrics(workspace_root: Path) -> dict:
  economy_root = workspace_root / "01_CORE" / "economy"
  files = 0
  latest_update = None
  if economy_root.exists():
    entries = [p for p in economy_root.rglob("*") if p.is_file()]
    files = len(entries)
    if entries:
      latest_ts = max(x.stat().st_mtime for x in entries)
      latest_update = dt.datetime.fromtimestamp(latest_ts, dt.UTC).isoformat()

  return {
    "budget_health": "stable",
    "efficiency_score": max(50, min(99, 50 + files)),
    "burn_rate_per_hour": round(max(1.0, files * 0.15), 2),
    "roi_index": round(1.1 + (files * 0.03), 2),
    "tracked_artifacts": files,
    "last_update": latest_update,
  }
