from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class HealthStatus:
  status: str
  checks: dict[str, str] = field(default_factory=dict)
  details: dict[str, Any] = field(default_factory=dict)
  checked_at: str = field(default_factory=_utc_now_iso)


class HealthMonitor:
  def __init__(self) -> None:
    self._lock = RLock()
    self._latest = HealthStatus(status="unknown")

  def monitor_system_health(self, checks: dict[str, bool], details: dict[str, Any] | None = None) -> HealthStatus:
    normalized = {k: ("healthy" if v else "degraded") for k, v in checks.items()}
    status = "healthy" if all(v == "healthy" for v in normalized.values()) else "degraded"
    row = HealthStatus(status=status, checks=normalized, details=dict(details or {}))
    with self._lock:
      self._latest = row
      return row

  def latest(self) -> HealthStatus:
    with self._lock:
      return self._latest


def monitor_system(metrics: dict, anomalies: dict) -> dict:
  healthy = anomalies.get("count", 0) == 0 and int(metrics.get("cpu_count", 0)) > 0
  return {
    "status": "healthy" if healthy else "degraded",
    "checks": {
      "cpu_detected": int(metrics.get("cpu_count", 0)) > 0,
      "anomalies_clear": anomalies.get("count", 0) == 0,
    },
  }
