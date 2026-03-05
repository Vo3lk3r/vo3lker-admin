from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path


def _count_files(path: Path, pattern: str) -> int:
  if not path.exists():
    return 0
  return len(list(path.rglob(pattern)))


def collect_system_data(workspace_root: Path) -> dict:
  now = dt.datetime.now(dt.UTC).isoformat()
  queue_yaml = _count_files(workspace_root / "00_INBOX", "*.yaml") + _count_files(workspace_root / "_INBOX", "*.yaml")
  log_files = _count_files(workspace_root, "*.log")
  py_files = _count_files(workspace_root / "01_CORE", "*.py")
  usage_snapshot = {
    "timestamp": now,
    "cpu_count": os.cpu_count() or 0,
    "queue_items": queue_yaml,
    "log_files": log_files,
    "python_modules": py_files,
    "core_dirs": len([p for p in (workspace_root / "01_CORE").glob("*") if p.is_dir()]) if (workspace_root / "01_CORE").exists() else 0,
  }
  return usage_snapshot


def persist_raw_data(data_path: Path, payload: dict) -> Path:
  data_path.parent.mkdir(parents=True, exist_ok=True)
  rows = []
  if data_path.exists():
    rows = json.loads(data_path.read_text(encoding="utf-8"))
  rows.append(payload)
  data_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
  return data_path
