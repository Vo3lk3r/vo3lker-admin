from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path


TOKEN_RE = re.compile(r"[a-zA-Z0-9_]+")


def _tokenize(text: str) -> list[str]:
  return [x.lower() for x in TOKEN_RE.findall(text)]


def _vectorize(text: str) -> dict[str, int]:
  return dict(Counter(_tokenize(text)))


def _cosine(a: dict[str, int], b: dict[str, int]) -> float:
  if not a or not b:
    return 0.0
  keys = set(a.keys()) | set(b.keys())
  dot = sum(a.get(k, 0) * b.get(k, 0) for k in keys)
  mag_a = math.sqrt(sum(v * v for v in a.values()))
  mag_b = math.sqrt(sum(v * v for v in b.values()))
  if mag_a == 0 or mag_b == 0:
    return 0.0
  return dot / (mag_a * mag_b)


class VectorStore:
  def __init__(self, storage_path: Path) -> None:
    self.storage_path = storage_path
    self.storage_path.parent.mkdir(parents=True, exist_ok=True)
    if not self.storage_path.exists():
      self.storage_path.write_text("[]", encoding="utf-8")

  def _load(self) -> list[dict]:
    return json.loads(self.storage_path.read_text(encoding="utf-8"))

  def _save(self, rows: list[dict]) -> None:
    self.storage_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")

  def upsert(self, doc_id: str, text: str, metadata: dict | None = None) -> None:
    rows = self._load()
    rows = [r for r in rows if r["doc_id"] != doc_id]
    rows.append(
      {
        "doc_id": doc_id,
        "vector": _vectorize(text),
        "metadata": metadata or {},
      }
    )
    self._save(rows)

  def search(self, query: str, top_k: int = 5) -> list[dict]:
    qv = _vectorize(query)
    scores: list[dict] = []
    for row in self._load():
      score = _cosine(qv, row.get("vector", {}))
      scores.append({"doc_id": row["doc_id"], "score": round(score, 6), "metadata": row.get("metadata", {})})
    scores.sort(key=lambda x: x["score"], reverse=True)
    return scores[:top_k]
