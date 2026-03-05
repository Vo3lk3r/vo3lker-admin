from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from threading import RLock
from uuid import uuid4


def _utc_now() -> datetime:
  return datetime.now(timezone.utc)


def _utc_now_iso() -> str:
  return _utc_now().isoformat()


@dataclass(slots=True)
class ResourcePool:
  total_cpu_units: int
  total_memory_mb: int
  total_io_tokens: int
  reserved_cpu_units: int = 0
  reserved_memory_mb: int = 0
  reserved_io_tokens: int = 0

  def available(self) -> dict[str, int]:
    return {
      "cpu_units": self.total_cpu_units - self.reserved_cpu_units,
      "memory_mb": self.total_memory_mb - self.reserved_memory_mb,
      "io_tokens": self.total_io_tokens - self.reserved_io_tokens,
    }


@dataclass(slots=True)
class ResourceLease:
  lease_id: str
  agent_id: str
  cpu_units: int
  memory_mb: int
  io_tokens: int
  expires_at: str
  created_at: str = field(default_factory=_utc_now_iso)


class ResourceManager:
  def __init__(self, pool: ResourcePool) -> None:
    self._lock = RLock()
    self._pool = pool
    self._leases: dict[str, ResourceLease] = {}

  def allocate(
    self,
    agent_id: str,
    cpu_units: int,
    memory_mb: int,
    io_tokens: int,
    lease_seconds: int = 300,
  ) -> ResourceLease:
    if not agent_id.strip():
      raise ValueError("Agent id is required.")
    if min(cpu_units, memory_mb, io_tokens) < 0:
      raise ValueError("Resource values must be non-negative.")
    if lease_seconds <= 0:
      raise ValueError("Lease duration must be greater than zero.")

    with self._lock:
      self.cleanup_expired_leases()
      available = self._pool.available()
      if cpu_units > available["cpu_units"]:
        raise RuntimeError("Insufficient CPU units.")
      if memory_mb > available["memory_mb"]:
        raise RuntimeError("Insufficient memory.")
      if io_tokens > available["io_tokens"]:
        raise RuntimeError("Insufficient IO tokens.")

      self._pool.reserved_cpu_units += cpu_units
      self._pool.reserved_memory_mb += memory_mb
      self._pool.reserved_io_tokens += io_tokens

      lease = ResourceLease(
        lease_id=f"lease-{uuid4()}",
        agent_id=agent_id.strip(),
        cpu_units=cpu_units,
        memory_mb=memory_mb,
        io_tokens=io_tokens,
        expires_at=(_utc_now() + timedelta(seconds=lease_seconds)).isoformat(),
      )
      self._leases[lease.lease_id] = lease
      return lease

  def release(self, lease_id: str) -> ResourceLease:
    with self._lock:
      lease = self._leases.pop(lease_id, None)
      if lease is None:
        raise KeyError(f"Unknown lease id: {lease_id}")
      self._pool.reserved_cpu_units -= lease.cpu_units
      self._pool.reserved_memory_mb -= lease.memory_mb
      self._pool.reserved_io_tokens -= lease.io_tokens
      return lease

  def cleanup_expired_leases(self) -> list[str]:
    with self._lock:
      now = _utc_now()
      expired_ids = [
        lease_id
        for lease_id, lease in self._leases.items()
        if datetime.fromisoformat(lease.expires_at) <= now
      ]
      for lease_id in expired_ids:
        self.release(lease_id)
      return expired_ids

  def active_leases_for_agent(self, agent_id: str) -> list[ResourceLease]:
    with self._lock:
      return [x for x in self._leases.values() if x.agent_id == agent_id]

  def available_resources(self) -> dict[str, int]:
    with self._lock:
      self.cleanup_expired_leases()
      return self._pool.available()
