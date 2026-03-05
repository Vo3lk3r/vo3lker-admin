from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class MarketSnapshot:
  demand_score: float
  competition_score: float
  growth_score: float
  volatility_score: float
  metadata: dict[str, Any] = field(default_factory=dict)


class MarketAnalyzer:
  def analyze_market_data(self, signals: dict[str, Any]) -> MarketSnapshot:
    demand = max(0.0, min(1.0, float(signals.get("demand", 0.5))))
    competition = max(0.0, min(1.0, float(signals.get("competition", 0.5))))
    growth = max(0.0, min(1.0, float(signals.get("growth", 0.5))))
    volatility = max(0.0, min(1.0, float(signals.get("volatility", 0.3))))
    return MarketSnapshot(
      demand_score=round(demand, 6),
      competition_score=round(competition, 6),
      growth_score=round(growth, 6),
      volatility_score=round(volatility, 6),
      metadata={"raw": dict(signals)},
    )

