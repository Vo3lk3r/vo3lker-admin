from __future__ import annotations

from dataclasses import dataclass
from threading import RLock


@dataclass(slots=True)
class ResourceUsage:
  cpu_units: int = 0
  memory_mb: int = 0
  io_tokens: int = 0


class ResourceLimits:
  def __init__(self, max_cpu_units: int = 8, max_memory_mb: int = 4096, max_io_tokens: int = 10000) -> None:
    self.max_cpu_units = max_cpu_units
    self.max_memory_mb = max_memory_mb
    self.max_io_tokens = max_io_tokens
    self._lock = RLock()
    self._usage = ResourceUsage()

  def reserve(self, cpu_units: int, memory_mb: int, io_tokens: int) -> tuple[bool, str]:
    with self._lock:
      next_cpu = self._usage.cpu_units + cpu_units
      next_mem = self._usage.memory_mb + memory_mb
      next_io = self._usage.io_tokens + io_tokens
      if next_cpu > self.max_cpu_units:
        return False, "cpu_limit_exceeded"
      if next_mem > self.max_memory_mb:
        return False, "memory_limit_exceeded"
      if next_io > self.max_io_tokens:
        return False, "io_limit_exceeded"
      self._usage.cpu_units = next_cpu
      self._usage.memory_mb = next_mem
      self._usage.io_tokens = next_io
      return True, "resource_reserved"

  def release(self, cpu_units: int, memory_mb: int, io_tokens: int) -> None:
    with self._lock:
      self._usage.cpu_units = max(0, self._usage.cpu_units - cpu_units)
      self._usage.memory_mb = max(0, self._usage.memory_mb - memory_mb)
      self._usage.io_tokens = max(0, self._usage.io_tokens - io_tokens)

  def usage(self) -> ResourceUsage:
    with self._lock:
      return ResourceUsage(
        cpu_units=self._usage.cpu_units,
        memory_mb=self._usage.memory_mb,
        io_tokens=self._usage.io_tokens,
      )
