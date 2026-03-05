from __future__ import annotations

from dataclasses import asdict
from typing import Any

from prediction_engine import PredictionEngine
from scenario_generator import Scenario


class SimulationEngine:
  def __init__(self, predictor: PredictionEngine) -> None:
    self.predictor = predictor

  def simulate_scenarios(self, scenarios: list[Scenario]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for scn in scenarios:
      pred = self.predictor.predict_outcomes(scn.scenario_id, scn.modifiers)
      rows.append(
        {
          "scenario": asdict(scn),
          "prediction": asdict(pred),
        }
      )
    return rows
