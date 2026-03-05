from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class Alert:
  severity: str
  message: str
  source: str
  metadata: dict[str, Any] = field(default_factory=dict)
  created_at: str = field(default_factory=_utc_now_iso)


class AlertEngine:
  def __init__(self) -> None:
    self._lock = RLock()
    self._alerts: list[Alert] = []

  def generate_alerts(self, severity: str, message: str, source: str, metadata: dict[str, Any] | None = None) -> Alert:
    row = Alert(severity=severity.strip().lower(), message=message.strip(), source=source.strip(), metadata=dict(metadata or {}))
    with self._lock:
      self._alerts.append(row)
      return row

  def evaluate_metric_threshold(self, metric_name: str, value: float, threshold: float, source: str) -> Alert | None:
    if value > threshold:
      return self.generate_alerts(
        severity="warning",
        message=f"Metric threshold exceeded: {metric_name}={value} > {threshold}",
        source=source,
        metadata={"metric": metric_name, "value": value, "threshold": threshold},
      )
    return None

  def recent_alerts(self, limit: int = 100) -> list[Alert]:
    with self._lock:
      return self._alerts[-limit:]


def generate_alerts(anomalies: dict, health: dict) -> dict:
  alerts = []
  if health.get("status") != "healthy":
    alerts.append({"severity": "critical", "message": "System health degraded"})
  for item in anomalies.get("items", []):
    alerts.append({"severity": "warning", "message": f"Anomaly detected: {item}"})
  return {"count": len(alerts), "alerts": alerts}
