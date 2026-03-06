from __future__ import annotations

from typing import Dict, Iterable

try:
    from .command_handler import CommandHandler
except ImportError:
    from command_handler import CommandHandler


class CommandRegistry:
    def __init__(self) -> None:
        self._handlers: Dict[str, CommandHandler] = {}

    def register(self, command_name: str, handler: CommandHandler) -> None:
        if not command_name:
            raise ValueError("Command name cannot be empty.")
        if not callable(handler):
            raise TypeError("Handler must be callable.")
        self._handlers[command_name] = handler

    def unregister(self, command_name: str) -> None:
        self._handlers.pop(command_name, None)

    def get_handler(self, command_name: str) -> CommandHandler:
        try:
            return self._handlers[command_name]
        except KeyError as exc:
            raise KeyError(f"No handler registered for command '{command_name}'.") from exc

    def has_handler(self, command_name: str) -> bool:
        return command_name in self._handlers

    def list_commands(self) -> Iterable[str]:
        return tuple(sorted(self._handlers.keys()))
