from __future__ import annotations

from typing import Callable, Dict, Optional, Tuple

try:
    from .command_handler import CommandHandler, CommandRequest
    from .command_registry import CommandRegistry
except ImportError:
    from command_handler import CommandHandler, CommandRequest
    from command_registry import CommandRegistry


CommandValidator = Callable[[CommandRequest], bool]


class CommandRouter:
    def __init__(self, registry: CommandRegistry) -> None:
        self._registry = registry
        self._validators: Dict[str, CommandValidator] = {}

    def register_validator(self, command_name: str, validator: CommandValidator) -> None:
        if not callable(validator):
            raise TypeError("Validator must be callable.")
        self._validators[command_name] = validator

    def validate(self, request: CommandRequest) -> Tuple[bool, Optional[str]]:
        if not request.name:
            return False, "Command name is required."
        if not self._registry.has_handler(request.name):
            return False, f"No handler registered for command '{request.name}'."
        validator = self._validators.get(request.name)
        if validator is None:
            return True, None
        try:
            if not validator(request):
                return False, f"Validation failed for command '{request.name}'."
        except Exception as exc:  # pragma: no cover - defensive safety
            return False, f"Validator raised error: {exc}"
        return True, None

    def route(self, request: CommandRequest) -> CommandHandler:
        return self._registry.get_handler(request.name)
