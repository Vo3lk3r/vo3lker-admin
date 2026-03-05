from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock
from typing import Any

from embedding_engine import EmbeddingEngine
from vector_store import VectorStore


@dataclass(slots=True)
class RetrievalResult:
  document_id: str
  score: float
  metadata: dict[str, Any] = field(default_factory=dict)


class RetrievalEngine:
  def __init__(self, embedding_engine: EmbeddingEngine, vector_store: VectorStore) -> None:
    self._lock = RLock()
    self._embedding_engine = embedding_engine
    self._vector_store = vector_store
    self._cache: dict[str, list[RetrievalResult]] = {}

  def retrieve_knowledge(self, query: str, limit: int = 5) -> list[RetrievalResult]:
    query_key = query.strip().lower()
    with self._lock:
      if query_key in self._cache:
        return self._cache[query_key]

    vector = self._embedding_engine.generate_embeddings(query)
    hits = self._vector_store.vector_search(vector, limit=limit)
    result = [
      RetrievalResult(
        document_id=row.document_id,
        score=round(score, 6),
        metadata=dict(row.metadata),
      )
      for row, score in hits
    ]
    with self._lock:
      self._cache[query_key] = result
    return result

  def clear_cache(self) -> None:
    with self._lock:
      self._cache.clear()
