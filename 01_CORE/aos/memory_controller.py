from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any
from uuid import uuid4


WORD_RE = re.compile(r"[a-zA-Z0-9_]+")


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


def _embed(text: str) -> dict[str, float]:
  tokens = [x.lower() for x in WORD_RE.findall(text)]
  if not tokens:
    return {}
  count: dict[str, float] = {}
  for token in tokens:
    count[token] = count.get(token, 0.0) + 1.0
  norm = math.sqrt(sum(v * v for v in count.values())) or 1.0
  return {k: v / norm for k, v in count.items()}


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
  if not a or not b:
    return 0.0
  if len(a) > len(b):
    a, b = b, a
  return sum(v * b.get(k, 0.0) for k, v in a.items())


@dataclass(slots=True)
class MemoryRecord:
  memory_id: str
  memory_type: str
  key: str
  value: dict[str, Any]
  vector: dict[str, float] = field(default_factory=dict)
  created_at: str = field(default_factory=_utc_now_iso)


class MemoryController:
  def __init__(self) -> None:
    self._lock = RLock()
    self._short_term: dict[str, MemoryRecord] = {}
    self._long_term: dict[str, MemoryRecord] = {}
    self._vector_index: dict[str, MemoryRecord] = {}

  def put_short_term(self, key: str, value: dict[str, Any]) -> MemoryRecord:
    record = MemoryRecord(memory_id=f"mem-{uuid4()}", memory_type="short_term", key=key, value=dict(value))
    with self._lock:
      self._short_term[key] = record
      return record

  def put_long_term(self, key: str, value: dict[str, Any]) -> MemoryRecord:
    record = MemoryRecord(memory_id=f"mem-{uuid4()}", memory_type="long_term", key=key, value=dict(value))
    with self._lock:
      self._long_term[key] = record
      return record

  def put_vector_memory(self, text: str, value: dict[str, Any], key: str | None = None) -> MemoryRecord:
    idx_key = key or f"vec-{uuid4()}"
    record = MemoryRecord(
      memory_id=f"mem-{uuid4()}",
      memory_type="vector",
      key=idx_key,
      value=dict(value),
      vector=_embed(text),
    )
    with self._lock:
      self._vector_index[idx_key] = record
      return record

  def get_short_term(self, key: str) -> MemoryRecord:
    with self._lock:
      rec = self._short_term.get(key)
      if rec is None:
        raise KeyError(f"Unknown short-term memory key: {key}")
      return rec

  def get_long_term(self, key: str) -> MemoryRecord:
    with self._lock:
      rec = self._long_term.get(key)
      if rec is None:
        raise KeyError(f"Unknown long-term memory key: {key}")
      return rec

  def vector_search(self, query: str, limit: int = 5) -> list[tuple[MemoryRecord, float]]:
    query_vec = _embed(query)
    with self._lock:
      scored = [
        (record, _cosine(query_vec, record.vector))
        for record in self._vector_index.values()
      ]
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]
