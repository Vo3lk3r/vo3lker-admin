from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


class AuditLogger:
  def __init__(self, log_path: str | Path) -> None:
    self._lock = RLock()
    self._log_path = Path(log_path)
    self._log_path.parent.mkdir(parents=True, exist_ok=True)
    self._log_path.touch(exist_ok=True)

  def log(self, event: str, payload: dict[str, Any]) -> None:
    line = {"time": _utc_now_iso(), "event": event, "payload": payload}
    with self._lock:
      with self._log_path.open("a", encoding="utf-8") as fp:
        fp.write(json.dumps(line, ensure_ascii=True) + "\n")
