from __future__ import annotations

import datetime as dt
from pathlib import Path


def capture_logs(log_path: Path, source: str, level: str, message: str) -> dict:
  log_path.parent.mkdir(parents=True, exist_ok=True)
  line = f"{dt.datetime.now(dt.UTC).isoformat()} [{level.upper()}] {source}: {message}\n"
  with log_path.open("a", encoding="utf-8") as handle:
    handle.write(line)
  return {"source": source, "level": level.upper(), "message": message}


def read_recent_logs(log_path: Path, limit: int = 120) -> list[str]:
  if not log_path.exists():
    return []
  with log_path.open("r", encoding="utf-8", errors="ignore") as handle:
    lines = handle.readlines()
  return [x.rstrip("\n") for x in lines[-limit:]]
