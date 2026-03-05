from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any, Callable


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


ToolHandler = Callable[[str, dict[str, Any]], dict[str, Any]]


@dataclass(slots=True)
class ToolResult:
  ok: bool
  tool: str
  action: str
  output: dict[str, Any] = field(default_factory=dict)
  error: str | None = None
  meta: dict[str, Any] = field(default_factory=dict)
  timestamp: str = field(default_factory=_utc_now_iso)


class ToolExecutor:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.log_path = self.root / "01_CORE" / "tools" / "tools.log"
    self.log_path.parent.mkdir(parents=True, exist_ok=True)
    self.log_path.touch(exist_ok=True)
    self._lock = RLock()
    self._handlers: dict[str, ToolHandler] = {}

  def register_tool(self, name: str, handler: ToolHandler) -> None:
    if not name.strip():
      raise ValueError("Tool name is required.")
    with self._lock:
      self._handlers[name.strip().lower()] = handler

  def execute_tools(self, tool: str, action: str, payload: dict[str, Any] | None = None) -> ToolResult:
    payload_dict = self._validate_input(payload)
    tool_key = tool.strip().lower()
    action_key = action.strip().lower()
    with self._lock:
      handler = self._handlers.get(tool_key)

    if handler is None:
      result = ToolResult(ok=False, tool=tool_key, action=action_key, error=f"Unknown tool: {tool_key}")
      self._log_result(result)
      return result

    try:
      output = dict(handler(action_key, payload_dict) or {})
      result = ToolResult(ok=True, tool=tool_key, action=action_key, output=output)
      self._log_result(result)
      return result
    except Exception as exc:
      result = ToolResult(ok=False, tool=tool_key, action=action_key, error=str(exc))
      self._log_result(result)
      return result

  def _validate_input(self, payload: dict[str, Any] | None) -> dict[str, Any]:
    if payload is None:
      return {}
    if not isinstance(payload, dict):
      raise ValueError("Input payload must be a dictionary.")
    return dict(payload)

  def _log_result(self, result: ToolResult) -> None:
    with self._lock:
      with self.log_path.open("a", encoding="utf-8") as fp:
        fp.write(json.dumps(asdict(result), ensure_ascii=True) + "\n")
