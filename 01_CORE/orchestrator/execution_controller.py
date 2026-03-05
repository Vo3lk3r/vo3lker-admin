from __future__ import annotations

import datetime as dt


def execute_workflow(routed_workflow: dict, context: dict) -> dict:
  executed = []
  for step in routed_workflow.get("steps", []):
    executed.append(
      {
        "step_id": step.get("step_id"),
        "name": step.get("name"),
        "agent": step.get("agent"),
        "tool": step.get("tool"),
        "status": "done",
        "executed_at": dt.datetime.now(dt.UTC).isoformat(),
      }
    )
  return {
    "status": "ok",
    "executed_steps": executed,
    "count": len(executed),
    "intent": context.get("request_intent"),
  }
