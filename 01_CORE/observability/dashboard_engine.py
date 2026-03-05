from __future__ import annotations

import datetime as dt


def build_dashboard(metrics: dict, health: dict, anomalies: dict, alerts: dict, root_cause: dict) -> dict:
  return {
    "generated_at": dt.datetime.now(dt.UTC).isoformat(),
    "metrics": metrics,
    "health": health,
    "anomalies": anomalies,
    "alerts": alerts,
    "root_cause": root_cause,
  }
