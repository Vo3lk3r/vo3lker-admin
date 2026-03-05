from __future__ import annotations

from dataclasses import dataclass
from threading import RLock


@dataclass(slots=True)
class ResourceSnapshot:
  total_cpu: int
  total_memory_mb: int
  used_cpu: int = 0
  used_memory_mb: int = 0

  def available(self) -> dict[str, int]:
    return {
      "cpu": self.total_cpu - self.used_cpu,
      "memory_mb": self.total_memory_mb - self.used_memory_mb,
    }


class ResourceManager:
  def __init__(self, total_cpu: int = 8, total_memory_mb: int = 4096) -> None:
    self._lock = RLock()
    self._snapshot = ResourceSnapshot(total_cpu=total_cpu, total_memory_mb=total_memory_mb)
    self._allocations: dict[str, dict[str, int]] = {}

  def control_resources(self, owner_id: str, cpu: int, memory_mb: int) -> tuple[bool, str]:
    with self._lock:
      available = self._snapshot.available()
      if cpu > available["cpu"]:
        return False, "cpu_exceeded"
      if memory_mb > available["memory_mb"]:
        return False, "memory_exceeded"
      self._snapshot.used_cpu += cpu
      self._snapshot.used_memory_mb += memory_mb
      self._allocations[owner_id] = {"cpu": cpu, "memory_mb": memory_mb}
      return True, "allocated"

  def release(self, owner_id: str) -> None:
    with self._lock:
      allocation = self._allocations.pop(owner_id, None)
      if not allocation:
        return
      self._snapshot.used_cpu = max(0, self._snapshot.used_cpu - allocation["cpu"])
      self._snapshot.used_memory_mb = max(0, self._snapshot.used_memory_mb - allocation["memory_mb"])

  def usage(self) -> ResourceSnapshot:
    with self._lock:
      return ResourceSnapshot(
        total_cpu=self._snapshot.total_cpu,
        total_memory_mb=self._snapshot.total_memory_mb,
        used_cpu=self._snapshot.used_cpu,
        used_memory_mb=self._snapshot.used_memory_mb,
      )
