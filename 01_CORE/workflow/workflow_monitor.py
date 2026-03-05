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
class WorkflowEvent:
  event: str
  payload: dict[str, Any] = field(default_factory=dict)
  time: str = field(default_factory=_utc_now_iso)


class WorkflowMonitor:
  def __init__(self, log_path: str | Path) -> None:
    self._lock = RLock()
    self._events: list[WorkflowEvent] = []
    self._log_path = Path(log_path)
    self._log_path.parent.mkdir(parents=True, exist_ok=True)
    self._log_path.touch(exist_ok=True)

  def monitor_progress(self, event: str, payload: dict[str, Any] | None = None) -> WorkflowEvent:
    row = WorkflowEvent(event=event, payload=dict(payload or {}))
    with self._lock:
      self._events.append(row)
      with self._log_path.open("a", encoding="utf-8") as fp:
        fp.write(json.dumps({"time": row.time, "event": row.event, "payload": row.payload}, ensure_ascii=True) + "\n")
      return row

  def history(self, limit: int = 100) -> list[WorkflowEvent]:
    with self._lock:
      return self._events[-limit:]
