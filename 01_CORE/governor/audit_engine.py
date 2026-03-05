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
class AuditEvent:
  event: str
  payload: dict[str, Any] = field(default_factory=dict)
  timestamp: str = field(default_factory=_utc_now_iso)


class AuditEngine:
  def __init__(self, log_path: str | Path) -> None:
    self._lock = RLock()
    self._events: list[AuditEvent] = []
    self._log_path = Path(log_path)
    self._log_path.parent.mkdir(parents=True, exist_ok=True)
    self._log_path.touch(exist_ok=True)

  def audit_all_system_actions(self, event: str, payload: dict[str, Any] | None = None) -> AuditEvent:
    row = AuditEvent(event=event, payload=dict(payload or {}))
    with self._lock:
      self._events.append(row)
      with self._log_path.open("a", encoding="utf-8") as fp:
        fp.write(json.dumps({"time": row.timestamp, "event": row.event, "payload": row.payload}, ensure_ascii=True) + "\n")
      return row

  def history(self, limit: int = 200) -> list[AuditEvent]:
    with self._lock:
      return self._events[-limit:]
