from __future__ import annotations

import json
from pathlib import Path


class TaskQueueManager:
  def __init__(self, queue_path: Path) -> None:
    self.queue_path = queue_path
    self.queue_path.parent.mkdir(parents=True, exist_ok=True)
    if not self.queue_path.exists():
      self.queue_path.write_text("[]", encoding="utf-8")

  def _load(self) -> list[dict]:
    return json.loads(self.queue_path.read_text(encoding="utf-8"))

  def _save(self, queue: list[dict]) -> None:
    self.queue_path.write_text(json.dumps(queue, indent=2), encoding="utf-8")

  def enqueue_workflow(self, workflow: dict) -> dict:
    queue = self._load()
    queue.append(workflow)
    self._save(queue)
    return {"queued": True, "queue_length": len(queue)}

  def dequeue_workflow(self) -> dict | None:
    queue = self._load()
    if not queue:
      return None
    item = queue.pop(0)
    self._save(queue)
    return item
