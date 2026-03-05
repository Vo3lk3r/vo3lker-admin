from __future__ import annotations

import json
from pathlib import Path


class TaskQueueController:
  def __init__(self, queue_path: Path) -> None:
    self.queue_path = queue_path
    self.queue_path.parent.mkdir(parents=True, exist_ok=True)
    if not self.queue_path.exists():
      self.queue_path.write_text("[]", encoding="utf-8")

  def _load(self) -> list[dict]:
    return json.loads(self.queue_path.read_text(encoding="utf-8"))

  def _save(self, rows: list[dict]) -> None:
    self.queue_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")

  def enqueue(self, workflow: dict) -> dict:
    rows = self._load()
    rows.append(workflow)
    self._save(rows)
    return {"queued": True, "queue_size": len(rows)}

  def dequeue(self) -> dict | None:
    rows = self._load()
    if not rows:
      return None
    item = rows.pop(0)
    self._save(rows)
    return item
