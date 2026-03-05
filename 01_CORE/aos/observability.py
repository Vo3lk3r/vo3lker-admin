from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class MetricPoint:
  name: str
  value: float
  labels: dict[str, str] = field(default_factory=dict)
  recorded_at: str = field(default_factory=_utc_now_iso)


@dataclass(slots=True)
class Alert:
  alert_id: str
  severity: str
  message: str
  metadata: dict[str, Any] = field(default_factory=dict)
  created_at: str = field(default_factory=_utc_now_iso)


class ObservabilityLayer:
  def __init__(self, log_path: str | None = None) -> None:
    self._lock = RLock()
    self._metrics: list[MetricPoint] = []
    self._alerts: list[Alert] = []
    self._log_path = Path(log_path) if log_path else None
    if self._log_path:
      self._log_path.parent.mkdir(parents=True, exist_ok=True)
      self._log_path.touch(exist_ok=True)

  def record_metric(self, name: str, value: float, labels: dict[str, str] | None = None) -> MetricPoint:
    metric = MetricPoint(name=name, value=float(value), labels=dict(labels or {}))
    with self._lock:
      self._metrics.append(metric)
      self._write_log("METRIC", f"{metric.name}={metric.value}", metric.labels)
      return metric

  def raise_alert(self, severity: str, message: str, metadata: dict[str, Any] | None = None) -> Alert:
    alert = Alert(
      alert_id=f"alert-{len(self._alerts) + 1}",
      severity=severity.strip().lower(),
      message=message.strip(),
      metadata=dict(metadata or {}),
    )
    with self._lock:
      self._alerts.append(alert)
      self._write_log("ALERT", f"{alert.severity}: {alert.message}", alert.metadata)
      return alert

  def log_event(self, message: str, metadata: dict[str, Any] | None = None) -> None:
    with self._lock:
      self._write_log("EVENT", message, metadata or {})

  def metric_history(self, limit: int = 100) -> list[MetricPoint]:
    with self._lock:
      return self._metrics[-limit:]

  def alert_history(self, limit: int = 100) -> list[Alert]:
    with self._lock:
      return self._alerts[-limit:]

  def _write_log(self, level: str, message: str, metadata: dict[str, Any]) -> None:
    if not self._log_path:
      return
    metadata_str = ", ".join([f"{k}={v}" for k, v in metadata.items()]) if metadata else ""
    line = f"[{_utc_now_iso()}] {level} {message}"
    if metadata_str:
      line += f" | {metadata_str}"
    line += "\n"
    with self._log_path.open("a", encoding="utf-8") as fp:
      fp.write(line)
