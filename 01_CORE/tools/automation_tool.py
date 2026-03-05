from __future__ import annotations

from typing import Any


class AutomationTool:
  def run_automation(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
    if action.strip().lower() != "run":
      raise ValueError("AutomationTool supports only action 'run'.")
    steps = payload.get("steps", [])
    if not isinstance(steps, list):
      raise ValueError("steps must be a list.")
    outputs = []
    for index, step in enumerate(steps, start=1):
      row = {"step": index, "name": str(step), "status": "completed"}
      outputs.append(row)
    return {"steps_total": len(outputs), "steps": outputs}
