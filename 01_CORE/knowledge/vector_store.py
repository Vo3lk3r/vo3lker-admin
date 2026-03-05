from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock
from typing import Any


@dataclass(slots=True)
class VectorRecord:
  vector_id: str
  document_id: str
  vector: dict[str, float]
  metadata: dict[str, Any] = field(default_factory=dict)


class VectorStore:
  def __init__(self) -> None:
    self._lock = RLock()
    self._vectors: dict[str, VectorRecord] = {}

  def upsert_vector(self, vector_id: str, document_id: str, vector: dict[str, float], metadata: dict[str, Any] | None = None) -> VectorRecord:
    row = VectorRecord(
      vector_id=vector_id,
      document_id=document_id,
      vector=dict(vector),
      metadata=dict(metadata or {}),
    )
    with self._lock:
      self._vectors[vector_id] = row
      return row

  def vector_search(self, query_vector: dict[str, float], limit: int = 5) -> list[tuple[VectorRecord, float]]:
    with self._lock:
      scored = [(row, _cosine(query_vector, row.vector)) for row in self._vectors.values()]
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]

  def list_vectors(self) -> list[VectorRecord]:
    with self._lock:
      return list(self._vectors.values())


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
  if not a or not b:
    return 0.0
  if len(a) > len(b):
    a, b = b, a
  return sum(v * b.get(k, 0.0) for k, v in a.items())
