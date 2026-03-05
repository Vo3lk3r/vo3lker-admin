from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import RLock
from typing import Any, Callable


ToolHandler = Callable[[dict[str, Any]], dict[str, Any]]


class ToolExecutionLayer:
  def __init__(self, max_workers: int = 4) -> None:
    self._lock = RLock()
    self._tools: dict[str, ToolHandler] = {}
    self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="vo3lkr-agent-tools")

  def register_tool(self, tool_name: str, handler: ToolHandler) -> None:
    with self._lock:
      self._tools[tool_name] = handler

  def run_tools(self, tool_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    with self._lock:
      handler = self._tools.get(tool_name)
    if handler is None:
      raise KeyError(f"Unknown tool: {tool_name}")
    future = self._executor.submit(handler, dict(payload))
    return dict(future.result())

  def shutdown(self) -> None:
    self._executor.shutdown(wait=True)
