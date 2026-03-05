from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class AggregatedResponse:
  primary_model: str
  responses: list[dict[str, Any]] = field(default_factory=list)
  final_response: str = ""
  meta: dict[str, Any] = field(default_factory=dict)


class ResponseAggregator:
  def aggregate_model_outputs(self, rows: list[dict[str, Any]]) -> AggregatedResponse:
    if not rows:
      return AggregatedResponse(primary_model="", responses=[], final_response="", meta={"count": 0})
    primary = rows[0].get("model_id", "")
    best = max(rows, key=lambda x: float(x.get("quality_score", 0.0)))
    final_text = str(best.get("response", ""))
    return AggregatedResponse(
      primary_model=primary,
      responses=rows,
      final_response=final_text,
      meta={"count": len(rows), "best_model": best.get("model_id", "")},
    )
