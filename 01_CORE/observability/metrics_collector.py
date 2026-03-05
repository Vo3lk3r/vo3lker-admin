from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class MetricPoint:
  name: str
  value: float
  labels: dict[str, str] = field(default_factory=dict)
  timestamp: str = field(default_factory=_utc_now_iso)


class MetricsCollector:
  def __init__(self) -> None:
    self._lock = RLock()
    self._metrics: list[MetricPoint] = []

  def collect_metrics(self, name: str, value: float, labels: dict[str, str] | None = None) -> MetricPoint:
    point = MetricPoint(name=name.strip(), value=float(value), labels=dict(labels or {}))
    with self._lock:
      self._metrics.append(point)
      return point

  def recent_metrics(self, limit: int = 200) -> list[MetricPoint]:
    with self._lock:
      return self._metrics[-limit:]
