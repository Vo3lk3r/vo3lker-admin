from __future__ import annotations

import datetime as dt
from pathlib import Path


def append_dashboard_log(log_path: Path, message: str, level: str = "INFO") -> None:
  timestamp = dt.datetime.now(dt.UTC).isoformat()
  line = f"{timestamp} [{level}] {message}\n"
  log_path.parent.mkdir(parents=True, exist_ok=True)
  with log_path.open("a", encoding="utf-8") as handle:
    handle.write(line)


def _tail_lines(path: Path, limit: int = 100) -> list[str]:
  if not path.exists():
    return []
  with path.open("r", encoding="utf-8", errors="ignore") as handle:
    lines = handle.readlines()
  return [x.rstrip("\n") for x in lines[-limit:]]


def get_logs(log_path: Path, limit: int = 100) -> dict:
  lines = _tail_lines(log_path, limit=limit)
  errors = [x for x in lines if "[ERROR]" in x or "[CRITICAL]" in x]
  return {
    "count": len(lines),
    "errors": len(errors),
    "lines": lines,
  }
