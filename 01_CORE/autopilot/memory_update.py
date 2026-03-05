from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class MemoryEntry:
  task_id: str
  goal_id: str
  result: dict[str, Any] = field(default_factory=dict)
  stored_at: str = field(default_factory=_utc_now_iso)


class MemoryUpdate:
  def __init__(self) -> None:
    self._lock = RLock()
    self._entries: dict[str, MemoryEntry] = {}

  def store_result(self, task_id: str, goal_id: str, result: dict[str, Any]) -> MemoryEntry:
    entry = MemoryEntry(task_id=task_id, goal_id=goal_id, result=dict(result))
    with self._lock:
      self._entries[task_id] = entry
      return entry

  def get_result(self, task_id: str) -> MemoryEntry | None:
    with self._lock:
      return self._entries.get(task_id)

  def goal_results(self, goal_id: str) -> list[MemoryEntry]:
    with self._lock:
      return [x for x in self._entries.values() if x.goal_id == goal_id]
