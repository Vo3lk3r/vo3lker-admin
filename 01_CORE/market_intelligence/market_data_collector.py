from __future__ import annotations

import datetime as dt
import json
from pathlib import Path


def collect_market_data(workspace_root: Path) -> dict:
  now = dt.datetime.now(dt.UTC).isoformat()
  core = workspace_root / "01_CORE"
  strategy_files = len(list((core / "strategy").glob("*"))) if (core / "strategy").exists() else 0
  economy_files = len(list((core / "economy").glob("*"))) if (core / "economy").exists() else 0
  output_logs = len(list((workspace_root / "output").rglob("*.log"))) if (workspace_root / "output").exists() else 0

  signals = {
    "timestamp": now,
    "market_volume_index": 40 + (strategy_files * 2),
    "competition_index": 30 + economy_files,
    "demand_proxy_index": 35 + (output_logs % 50),
    "price_pressure_index": 25 + ((strategy_files + economy_files) % 45),
  }
  return signals


def persist_market_data(path: Path, payload: dict) -> Path:
  path.parent.mkdir(parents=True, exist_ok=True)
  rows = []
  if path.exists():
    rows = json.loads(path.read_text(encoding="utf-8"))
  rows.append(payload)
  path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
  return path
