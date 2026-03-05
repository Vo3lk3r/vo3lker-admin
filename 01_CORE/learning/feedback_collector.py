from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class FeedbackEntry:
  task_id: str
  agent_id: str
  rating: float
  comment: str = ""
  signals: dict[str, Any] = field(default_factory=dict)
  created_at: str = field(default_factory=_utc_now_iso)


class FeedbackCollector:
  def __init__(self) -> None:
    self._lock = RLock()
    self._entries: list[FeedbackEntry] = []

  def collect_feedback(
    self,
    task_id: str,
    agent_id: str,
    rating: float,
    comment: str = "",
    signals: dict[str, Any] | None = None,
  ) -> FeedbackEntry:
    if not task_id.strip() or not agent_id.strip():
      raise ValueError("task_id and agent_id are required.")
    if rating < 0 or rating > 1:
      raise ValueError("rating must be between 0 and 1.")
    row = FeedbackEntry(
      task_id=task_id.strip(),
      agent_id=agent_id.strip(),
      rating=rating,
      comment=comment.strip(),
      signals=dict(signals or {}),
    )
    with self._lock:
      self._entries.append(row)
      return row

  def list_feedback(self, limit: int = 100) -> list[FeedbackEntry]:
    with self._lock:
      return self._entries[-limit:]
