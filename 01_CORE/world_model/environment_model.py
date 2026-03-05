from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class EnvironmentModel:
  factors: dict[str, float] = field(default_factory=dict)
  metadata: dict[str, Any] = field(default_factory=dict)
  updated_at: str = field(default_factory=_utc_now_iso)


class EnvironmentEngine:
  def model_environment(self, signals: dict[str, Any]) -> EnvironmentModel:
    backlog = float(signals.get("backlog", 0.0))
    error_rate = float(signals.get("error_rate", 0.0))
    load = float(signals.get("utilization", 0.0))
    uncertainty = min(1.0, (backlog / 100.0) + (error_rate * 0.8) + (load * 0.2))
    factors = {
      "backlog_pressure": round(min(1.0, backlog / 50.0), 6),
      "error_pressure": round(min(1.0, error_rate), 6),
      "load_pressure": round(min(1.0, load), 6),
      "uncertainty": round(uncertainty, 6),
    }
    return EnvironmentModel(factors=factors, metadata={"signals": dict(signals)})
