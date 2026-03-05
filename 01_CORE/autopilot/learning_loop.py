from __future__ import annotations


def learn_from_outcomes(evaluation: dict, retries: dict) -> dict:
  score = float(evaluation.get("score", 0.0))
  retry_count = int(retries.get("count", 0))
  if score >= 95 and retry_count == 0:
    lesson = "increase autonomy safely"
  elif score >= 70:
    lesson = "maintain autonomy and improve weak steps"
  else:
    lesson = "reduce autonomy and add safety checkpoints"
  return {"lesson": lesson, "score": score, "retry_count": retry_count}
