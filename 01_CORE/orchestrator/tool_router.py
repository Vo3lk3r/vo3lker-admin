from __future__ import annotations

from threading import RLock
from typing import Any, Callable


ToolHandler = Callable[[dict[str, Any]], dict[str, Any]]


class ToolRouter:
  def __init__(self) -> None:
    self._lock = RLock()
    self._tools: dict[str, ToolHandler] = {}

  def register_tool(self, tool_name: str, handler: ToolHandler) -> None:
    if not tool_name.strip():
      raise ValueError("tool_name is required.")
    with self._lock:
      self._tools[tool_name] = handler

  def call(self, tool_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    with self._lock:
      handler = self._tools.get(tool_name)
    if handler is None:
      raise KeyError(f"Unknown tool: {tool_name}")
    return dict(handler(dict(payload)) or {})

  def list_tools(self) -> list[str]:
    with self._lock:
      return sorted(self._tools.keys())


def route_tools(workflow: dict) -> dict:
  routed = []
  for step in workflow.get("steps", []):
    name = step.get("name", "")
    if "context" in name:
      tool = "filesystem"
    elif "implement" in name or "execute" in name:
      tool = "shell"
    elif "validate" in name or "monitor" in name:
      tool = "validator"
    else:
      tool = "planner"
    routed.append({**step, "tool": tool})
  return {"steps": routed, "count": len(routed)}
