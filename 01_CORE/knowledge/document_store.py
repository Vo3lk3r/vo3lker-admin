from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class Document:
  document_id: str
  title: str
  content: str
  metadata: dict[str, Any] = field(default_factory=dict)
  created_at: str = field(default_factory=_utc_now_iso)
  updated_at: str = field(default_factory=_utc_now_iso)


class DocumentStore:
  def __init__(self, db_path: str | Path) -> None:
    self._lock = RLock()
    self._db_path = Path(db_path)
    self._db_path.parent.mkdir(parents=True, exist_ok=True)
    if not self._db_path.exists():
      self._write({"documents": {}})

  def store_documents(self, title: str, content: str, metadata: dict[str, Any] | None = None) -> Document:
    if not title.strip() or not content.strip():
      raise ValueError("title and content are required.")
    doc = Document(
      document_id=f"doc-{uuid4()}",
      title=title.strip(),
      content=content.strip(),
      metadata=dict(metadata or {}),
    )
    with self._lock:
      data = self._read()
      data.setdefault("documents", {})[doc.document_id] = self._to_dict(doc)
      self._write(data)
      return doc

  def get_document(self, document_id: str) -> Document:
    with self._lock:
      row = self._read().get("documents", {}).get(document_id)
      if row is None:
        raise KeyError(f"Unknown document id: {document_id}")
      return self._from_dict(row)

  def list_documents(self) -> list[Document]:
    with self._lock:
      rows = self._read().get("documents", {}).values()
      return [self._from_dict(row) for row in rows]

  def _read(self) -> dict[str, Any]:
    try:
      data = json.loads(self._db_path.read_text(encoding="utf-8"))
      if not isinstance(data, dict):
        return {"documents": {}}
      data.setdefault("documents", {})
      return data
    except json.JSONDecodeError:
      return {"documents": {}}

  def _write(self, payload: dict[str, Any]) -> None:
    self._db_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

  def _to_dict(self, row: Document) -> dict[str, Any]:
    return {
      "document_id": row.document_id,
      "title": row.title,
      "content": row.content,
      "metadata": row.metadata,
      "created_at": row.created_at,
      "updated_at": row.updated_at,
    }

  def _from_dict(self, row: dict[str, Any]) -> Document:
    return Document(
      document_id=str(row.get("document_id", "")),
      title=str(row.get("title", "")),
      content=str(row.get("content", "")),
      metadata=dict(row.get("metadata", {})),
      created_at=str(row.get("created_at", _utc_now_iso())),
      updated_at=str(row.get("updated_at", _utc_now_iso())),
    )
