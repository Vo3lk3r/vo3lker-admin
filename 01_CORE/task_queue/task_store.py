from __future__ import annotations

import json
from pathlib import Path
from threading import RLock
from typing import Any


class TaskStore:
  def __init__(self, db_path: str | Path) -> None:
    self._lock = RLock()
    self._db_path = Path(db_path)
    self._db_path.parent.mkdir(parents=True, exist_ok=True)
    if not self._db_path.exists():
      self._write({"tasks": {}})

  def read(self) -> dict[str, Any]:
    with self._lock:
      try:
        data = json.loads(self._db_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
          return {"tasks": {}}
        data.setdefault("tasks", {})
        return data
      except json.JSONDecodeError:
        return {"tasks": {}}

  def upsert_task(self, task_id: str, payload: dict[str, Any]) -> None:
    with self._lock:
      data = self.read()
      data.setdefault("tasks", {})[task_id] = dict(payload)
      self._write(data)

  def remove_task(self, task_id: str) -> None:
    with self._lock:
      data = self.read()
      data.setdefault("tasks", {}).pop(task_id, None)
      self._write(data)

  def _write(self, payload: dict[str, Any]) -> None:
    self._db_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
