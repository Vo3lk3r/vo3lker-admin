from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class IntegrationTarget:
  name: str
  endpoint: str


class IntegrationTool:
  def __init__(self) -> None:
    self._targets: dict[str, IntegrationTarget] = {}

  def register_target(self, name: str, endpoint: str) -> IntegrationTarget:
    if not name.strip() or not endpoint.strip():
      raise ValueError("name and endpoint are required.")
    row = IntegrationTarget(name=name.strip(), endpoint=endpoint.strip())
    self._targets[row.name] = row
    return row

  def run_integration(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
    action_key = action.strip().lower()
    if action_key == "register":
      row = self.register_target(str(payload.get("name", "")), str(payload.get("endpoint", "")))
      return {"target": {"name": row.name, "endpoint": row.endpoint}}
    if action_key == "send":
      name = str(payload.get("name", "")).strip()
      target = self._targets.get(name)
      if target is None:
        raise KeyError(f"Unknown integration target: {name}")
      data = payload.get("data", {})
      return {
        "target": {"name": target.name, "endpoint": target.endpoint},
        "sent": True,
        "data": data,
      }
    if action_key == "list":
      return {"targets": [{"name": x.name, "endpoint": x.endpoint} for x in self._targets.values()]}
    raise ValueError(f"Unsupported integration action: {action}")
