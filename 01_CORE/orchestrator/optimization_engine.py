from __future__ import annotations


def optimize_performance(monitoring: dict, execution_result: dict) -> dict:
  steps = int(execution_result.get("count", 0))
  queue_len = int(monitoring.get("queue_length", 0))
  throughput = round((steps * 10) / max(1, steps + queue_len), 2)
  suggestion = "increase parallelism" if throughput < 7 else "maintain current profile"
  return {"throughput_score": throughput, "suggestion": suggestion}
