from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class KnowledgeUpdate:
  document_id: str
  action: str
  details: dict[str, Any] = field(default_factory=dict)
  time: str = field(default_factory=_utc_now_iso)


class LearningEngine:
  def __init__(self) -> None:
    self._lock = RLock()
    self._updates: list[KnowledgeUpdate] = []

  def update_knowledge(self, document_id: str, action: str, details: dict[str, Any] | None = None) -> KnowledgeUpdate:
    if not document_id.strip() or not action.strip():
      raise ValueError("document_id and action are required.")
    row = KnowledgeUpdate(document_id=document_id, action=action, details=dict(details or {}))
    with self._lock:
      self._updates.append(row)
      return row

  def history(self, limit: int = 100) -> list[KnowledgeUpdate]:
    with self._lock:
      return self._updates[-limit:]
