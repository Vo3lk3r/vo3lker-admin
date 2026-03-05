from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class QualityReport:
  model_id: str
  quality_score: float
  confidence: float
  notes: dict[str, Any] = field(default_factory=dict)


class QualityEvaluator:
  def evaluate_response(self, model_id: str, response: str, task_type: str) -> QualityReport:
    text = str(response or "")
    length_score = min(1.0, len(text) / 800.0)
    task_bonus = 0.1 if task_type in {"coding", "planning", "reasoning"} else 0.05
    quality = max(0.0, min(1.0, length_score + task_bonus))
    confidence = max(0.0, min(1.0, (quality * 0.9) + 0.1))
    return QualityReport(
      model_id=model_id,
      quality_score=round(quality, 6),
      confidence=round(confidence, 6),
      notes={"response_length": len(text), "task_type": task_type},
    )
