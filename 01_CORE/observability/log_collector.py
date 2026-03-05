from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class LogEntry:
  source: str
  level: str
  message: str
  metadata: dict[str, Any] = field(default_factory=dict)
  timestamp: str = field(default_factory=_utc_now_iso)


class LogCollector:
  def __init__(self, log_path: str | Path) -> None:
    self._lock = RLock()
    self._entries: list[LogEntry] = []
    self._log_path = Path(log_path)
    self._log_path.parent.mkdir(parents=True, exist_ok=True)
    self._log_path.touch(exist_ok=True)

  def collect_logs(self, source: str, level: str, message: str, metadata: dict[str, Any] | None = None) -> LogEntry:
    entry = LogEntry(source=source.strip(), level=level.strip().lower(), message=message.strip(), metadata=dict(metadata or {}))
    with self._lock:
      self._entries.append(entry)
      with self._log_path.open("a", encoding="utf-8") as fp:
        fp.write(json.dumps({"time": entry.timestamp, "type": "log", "source": entry.source, "level": entry.level, "message": entry.message, "metadata": entry.metadata}, ensure_ascii=True) + "\n")
      return entry

  def recent_logs(self, limit: int = 100) -> list[LogEntry]:
    with self._lock:
      return self._entries[-limit:]
