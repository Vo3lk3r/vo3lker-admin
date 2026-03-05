from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4


@dataclass(slots=True)
class Scenario:
  scenario_id: str
  name: str
  modifiers: dict[str, float] = field(default_factory=dict)
  metadata: dict[str, Any] = field(default_factory=dict)


class ScenarioGenerator:
  def generate_future_scenarios(self, base_features: dict[str, float]) -> list[Scenario]:
    def clamp(v: float) -> float:
      return max(0.0, min(1.0, v))

    b = dict(base_features)
    return [
      Scenario(
        scenario_id=f"scn-{uuid4()}",
        name="stability",
        modifiers={k: clamp(v * 0.9) for k, v in b.items()},
      ),
      Scenario(
        scenario_id=f"scn-{uuid4()}",
        name="growth",
        modifiers={k: clamp(v * 1.05) for k, v in b.items()},
      ),
      Scenario(
        scenario_id=f"scn-{uuid4()}",
        name="stress",
        modifiers={k: clamp(v * 1.2) for k, v in b.items()},
      ),
    ]
