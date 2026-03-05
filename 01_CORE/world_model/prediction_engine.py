from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Prediction:
  scenario_id: str
  outcome_score: float
  risk_score: float
  details: dict[str, Any] = field(default_factory=dict)


class PredictionEngine:
  def predict_outcomes(self, scenario_id: str, features: dict[str, float]) -> Prediction:
    backlog = float(features.get("backlog_pressure", 0.0))
    error = float(features.get("error_pressure", 0.0))
    load = float(features.get("load_pressure", 0.0))
    uncertainty = float(features.get("uncertainty", 0.0))

    risk = max(0.0, min(1.0, (0.45 * error) + (0.35 * backlog) + (0.20 * uncertainty)))
    outcome = max(0.0, min(1.0, 1.0 - ((0.5 * risk) + (0.2 * load))))
    return Prediction(
      scenario_id=scenario_id,
      outcome_score=round(outcome, 6),
      risk_score=round(risk, 6),
      details={"features": dict(features)},
    )
