from __future__ import annotations

import datetime as dt
from pathlib import Path


def get_strategy(workspace_root: Path) -> dict:
  strategy_root = workspace_root / "01_CORE" / "strategy"
  plays: list[dict] = []
  if strategy_root.exists():
    for item in sorted(strategy_root.glob("*")):
      if not item.is_file():
        continue
      try:
        updated = dt.datetime.fromtimestamp(item.stat().st_mtime, dt.UTC).isoformat()
      except OSError:
        updated = None
      plays.append(
        {
          "name": item.name,
          "status": "tracked",
          "last_update": updated,
        }
      )

  if not plays:
    plays = [{"name": "default_strategy", "status": "active", "last_update": None}]

  return {
    "mode": "autonomous",
    "active_strategies": len(plays),
    "strategies": plays,
  }
