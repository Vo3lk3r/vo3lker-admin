from __future__ import annotations

import json
from pathlib import Path


class DocumentStore:
  def __init__(self, storage_path: Path) -> None:
    self.storage_path = storage_path
    self.storage_path.parent.mkdir(parents=True, exist_ok=True)
    if not self.storage_path.exists():
      self.storage_path.write_text("[]", encoding="utf-8")

  def _load(self) -> list[dict]:
    return json.loads(self.storage_path.read_text(encoding="utf-8"))

  def _save(self, docs: list[dict]) -> None:
    self.storage_path.write_text(json.dumps(docs, indent=2), encoding="utf-8")

  def add_document(self, doc: dict) -> dict:
    docs = self._load()
    docs.append(doc)
    self._save(docs)
    return doc

  def list_documents(self) -> list[dict]:
    return self._load()
