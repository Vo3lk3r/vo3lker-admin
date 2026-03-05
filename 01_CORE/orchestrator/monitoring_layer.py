from __future__ import annotations


def monitor_system(execution_result: dict, queue_state: dict) -> dict:
  done = int(execution_result.get("count", 0))
  queue_len = int(queue_state.get("queue_length", 0))
  health = "good" if done > 0 and queue_len >= 0 else "degraded"
  return {"health": health, "executed_steps": done, "queue_length": queue_len}
