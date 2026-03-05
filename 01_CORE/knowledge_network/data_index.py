from __future__ import annotations

import json
from pathlib import Path


class DataIndex:
  def __init__(self, storage_path: Path) -> None:
    self.storage_path = storage_path
    self.storage_path.parent.mkdir(parents=True, exist_ok=True)
    if not self.storage_path.exists():
      self.storage_path.write_text("{}", encoding="utf-8")

  def _load(self) -> dict:
    return json.loads(self.storage_path.read_text(encoding="utf-8"))

  def _save(self, index: dict) -> None:
    self.storage_path.write_text(json.dumps(index, indent=2), encoding="utf-8")

  def build(self, docs: list[dict]) -> dict:
    index: dict[str, list[str]] = {}
    for doc in docs:
      source = str(doc.get("source", "unknown"))
      index.setdefault(source, []).append(doc["id"])
    self._save(index)
    return index
