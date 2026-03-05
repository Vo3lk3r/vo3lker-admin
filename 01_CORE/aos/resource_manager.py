from __future__ import annotations

from dataclasses import dataclass
from threading import RLock


@dataclass(slots=True)
class ResourceSnapshot:
  total_cpu_units: int
  total_gpu_units: int
  used_cpu_units: int = 0
  used_gpu_units: int = 0

  def available(self) -> dict[str, int]:
    return {
      "cpu_units": self.total_cpu_units - self.used_cpu_units,
      "gpu_units": self.total_gpu_units - self.used_gpu_units,
    }


class ResourceManager:
  def __init__(self, total_cpu_units: int, total_gpu_units: int) -> None:
    if total_cpu_units < 0 or total_gpu_units < 0:
      raise ValueError("Resource totals must be non-negative.")
    self._lock = RLock()
    self._snapshot = ResourceSnapshot(total_cpu_units=total_cpu_units, total_gpu_units=total_gpu_units)
    self._allocations: dict[str, dict[str, int]] = {}

  def allocate(self, owner_id: str, cpu_units: int, gpu_units: int) -> dict[str, int]:
    if min(cpu_units, gpu_units) < 0:
      raise ValueError("Requested resources must be non-negative.")
    with self._lock:
      available = self._snapshot.available()
      if cpu_units > available["cpu_units"] or gpu_units > available["gpu_units"]:
        raise RuntimeError("Insufficient resources.")
      self._snapshot.used_cpu_units += cpu_units
      self._snapshot.used_gpu_units += gpu_units
      self._allocations[owner_id] = {
        "cpu_units": cpu_units,
        "gpu_units": gpu_units,
      }
      return dict(self._allocations[owner_id])

  def release(self, owner_id: str) -> dict[str, int]:
    with self._lock:
      allocation = self._allocations.pop(owner_id, None)
      if allocation is None:
        raise KeyError(f"No allocation found for owner: {owner_id}")
      self._snapshot.used_cpu_units -= allocation["cpu_units"]
      self._snapshot.used_gpu_units -= allocation["gpu_units"]
      return allocation

  def usage(self) -> ResourceSnapshot:
    with self._lock:
      return ResourceSnapshot(
        total_cpu_units=self._snapshot.total_cpu_units,
        total_gpu_units=self._snapshot.total_gpu_units,
        used_cpu_units=self._snapshot.used_cpu_units,
        used_gpu_units=self._snapshot.used_gpu_units,
      )
