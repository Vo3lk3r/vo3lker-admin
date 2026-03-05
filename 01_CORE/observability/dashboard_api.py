from __future__ import annotations

from dataclasses import asdict
from typing import Any

from alert_engine import AlertEngine
from event_bus import EventBus
from health_monitor import HealthMonitor
from log_collector import LogCollector
from metrics_collector import MetricsCollector
from trace_engine import TraceEngine


class DashboardAPI:
  def __init__(
    self,
    logs: LogCollector,
    metrics: MetricsCollector,
    traces: TraceEngine,
    alerts: AlertEngine,
    health: HealthMonitor,
    events: EventBus,
  ) -> None:
    self.logs = logs
    self.metrics = metrics
    self.traces = traces
    self.alerts = alerts
    self.health = health
    self.events = events

  def provide_dashboard_api(self, limit: int = 50) -> dict[str, Any]:
    return {
      "health": asdict(self.health.latest()),
      "logs": [asdict(x) for x in self.logs.recent_logs(limit)],
      "metrics": [asdict(x) for x in self.metrics.recent_metrics(limit)],
      "alerts": [asdict(x) for x in self.alerts.recent_alerts(limit)],
      "events": [asdict(x) for x in self.events.events(limit)],
    }
