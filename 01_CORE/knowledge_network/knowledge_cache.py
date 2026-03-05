from __future__ import annotations

import json
from pathlib import Path


class KnowledgeCache:
  def __init__(self, storage_path: Path) -> None:
    self.storage_path = storage_path
    self.storage_path.parent.mkdir(parents=True, exist_ok=True)
    if not self.storage_path.exists():
      self.storage_path.write_text("{}", encoding="utf-8")

  def _load(self) -> dict:
    return json.loads(self.storage_path.read_text(encoding="utf-8"))

  def _save(self, payload: dict) -> None:
    self.storage_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

  def get(self, key: str) -> dict | None:
    return self._load().get(key)

  def put(self, key: str, value: dict) -> None:
    data = self._load()
    data[key] = value
    self._save(data)
