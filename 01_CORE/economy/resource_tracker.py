from __future__ import annotations

from dataclasses import asdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class ResourceSnapshot:
  cpu_hours: float = 0.0
  memory_gb_hours: float = 0.0
  storage_gb: float = 0.0
  api_calls: int = 0
  metadata: dict[str, Any] = field(default_factory=dict)
  updated_at: str = field(default_factory=_utc_now_iso)


class ResourceTracker:
  def __init__(self) -> None:
    self._lock = RLock()
    self._snapshot = ResourceSnapshot()

  def track_system_resources(self, updates: dict[str, Any]) -> ResourceSnapshot:
    with self._lock:
      self._snapshot.cpu_hours += float(updates.get("cpu_hours", 0.0))
      self._snapshot.memory_gb_hours += float(updates.get("memory_gb_hours", 0.0))
      self._snapshot.storage_gb = max(self._snapshot.storage_gb, float(updates.get("storage_gb", self._snapshot.storage_gb)))
      self._snapshot.api_calls += int(updates.get("api_calls", 0))
      self._snapshot.metadata.update({k: v for k, v in updates.items() if k not in {"cpu_hours", "memory_gb_hours", "storage_gb", "api_calls"}})
      self._snapshot.updated_at = _utc_now_iso()
      return ResourceSnapshot(**asdict(self._snapshot))

  def snapshot(self) -> ResourceSnapshot:
    with self._lock:
      return ResourceSnapshot(**asdict(self._snapshot))
