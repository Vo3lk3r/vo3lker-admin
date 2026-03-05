from __future__ import annotations

import datetime as dt


def execute_workflows(dispatched: dict, autonomy_level: float) -> dict:
  results = []
  for idx, step in enumerate(dispatched.get("steps", []), start=1):
    # Lower autonomy increases chance of manual-hold state.
    if autonomy_level < 0.4 and idx == 1:
      status = "manual_hold"
    else:
      status = "success"
    results.append(
      {
        "step_id": step["step_id"],
        "agent": step["agent"],
        "status": status,
        "executed_at": dt.datetime.now(dt.UTC).isoformat(),
      }
    )
  return {"results": results, "count": len(results)}
