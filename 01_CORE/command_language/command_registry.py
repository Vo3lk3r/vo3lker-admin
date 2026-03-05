from __future__ import annotations


class CommandRegistry:
  def __init__(self) -> None:
    self._registry: dict[str, dict[str, object]] = {
      "system status": {
        "description": "Get system status summary.",
        "parameter_required": False,
      },
      "system map": {
        "description": "Generate architecture system map.",
        "parameter_required": False,
      },
      "system repair": {
        "description": "Run safe repair checks.",
        "parameter_required": False,
      },
      "agent list": {
        "description": "List known agents.",
        "parameter_required": False,
      },
      "agent start": {
        "description": "Start an agent by id.",
        "parameter_required": True,
      },
      "agent stop": {
        "description": "Stop an agent by id.",
        "parameter_required": True,
      },
      "tool list": {
        "description": "List available tools/scripts.",
        "parameter_required": False,
      },
      "tool run": {
        "description": "Run a tool script by relative path.",
        "parameter_required": True,
      },
      "workflow run": {
        "description": "Run a workflow script by id or path.",
        "parameter_required": True,
      },
      "memory search": {
        "description": "Search memory entries by key/value substring.",
        "parameter_required": True,
      },
      "memory store": {
        "description": "Store memory key/value using key=value format.",
        "parameter_required": True,
      },
    }

  def list_commands(self) -> list[dict[str, object]]:
    return [
      {"command": key, **value}
      for key, value in sorted(self._registry.items(), key=lambda x: x[0])
    ]

  def get(self, route_key: str) -> dict[str, object] | None:
    return self._registry.get(route_key)

  def validate(self, route_key: str, parameter: str) -> None:
    spec = self.get(route_key)
    if spec is None:
      raise ValueError(f"Unsupported command: {route_key}")
    if bool(spec.get("parameter_required", False)) and not parameter.strip():
      raise ValueError(f"Missing parameter for command: {route_key}")
