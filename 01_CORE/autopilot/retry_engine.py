from __future__ import annotations


def retry_failed_tasks(evaluation: dict, max_retries: int = 2) -> dict:
  retries = []
  for item in evaluation.get("failed", []):
    retries.append(
      {
        "step_id": item.get("step_id"),
        "retry_attempts": max_retries,
        "retry_status": "scheduled",
      }
    )
  return {"retries": retries, "count": len(retries)}
