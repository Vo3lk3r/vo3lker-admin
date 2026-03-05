from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from command_executor import CommandExecutor
from command_parser import ParsedCommand
from command_registry import CommandRegistry


class CommandRouter:
  def __init__(self, root: str | Path, registry: CommandRegistry | None = None) -> None:
    self.root = Path(root).resolve()
    self.registry = registry or CommandRegistry()
    self.executor = CommandExecutor(self.root)
    self._handlers: dict[str, Callable[[str], dict[str, Any]]] = {
      "system status": self.executor.system_status,
      "system map": self.executor.system_map,
      "system repair": self.executor.system_repair,
      "agent list": self.executor.agent_list,
      "agent start": self.executor.agent_start,
      "agent stop": self.executor.agent_stop,
      "tool list": self.executor.tool_list,
      "tool run": self.executor.tool_run,
      "workflow run": self.executor.workflow_run,
      "memory search": self.executor.memory_search,
      "memory store": self.executor.memory_store,
    }

  def route(self, command: ParsedCommand) -> dict[str, Any]:
    key = command.route_key
    self.registry.validate(key, command.parameter)
    handler = self._handlers.get(key)
    if handler is None:
      raise ValueError(f"No handler registered for {key}")
    parameter = command.parameter
    if command.extras:
      parameter = " ".join([parameter] + command.extras).strip()
    return handler(parameter)
