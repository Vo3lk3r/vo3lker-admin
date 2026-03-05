from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Decision:
  decision_id: str
  selected_scenario_id: str
  rationale: str
  confidence: float
  metadata: dict[str, Any] = field(default_factory=dict)


class DecisionEngine:
  def choose_optimal_decisions(self, simulation_rows: list[dict[str, Any]]) -> Decision:
    if not simulation_rows:
      return Decision(decision_id="dec-none", selected_scenario_id="", rationale="no_scenarios", confidence=0.0)
    best = max(simulation_rows, key=lambda x: float(x["prediction"].get("outcome_score", 0.0)) - float(x["prediction"].get("risk_score", 1.0)))
    scenario_id = str(best["scenario"].get("scenario_id", ""))
    outcome = float(best["prediction"].get("outcome_score", 0.0))
    risk = float(best["prediction"].get("risk_score", 1.0))
    confidence = max(0.0, min(1.0, outcome * (1.0 - (risk * 0.5))))
    return Decision(
      decision_id=f"dec-{scenario_id}",
      selected_scenario_id=scenario_id,
      rationale="selected_highest_outcome_minus_risk",
      confidence=round(confidence, 6),
      metadata={"outcome": outcome, "risk": risk},
    )
