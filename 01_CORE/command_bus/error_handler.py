from __future__ import annotations

import logging
from typing import Optional

try:
    from .command_handler import CommandRequest, CommandResult
except ImportError:
    from command_handler import CommandRequest, CommandResult


class ErrorHandler:
    def __init__(self, logger: logging.Logger) -> None:
        self._logger = logger

    def handle(
        self,
        request: CommandRequest,
        error: Exception,
        context: Optional[str] = None,
    ) -> CommandResult:
        message = f"{context + ': ' if context else ''}{error}"
        self._logger.exception("Command '%s' failed: %s", request.name, message)
        return CommandResult(
            success=False,
            command=request.name,
            error=message,
            correlation_id=request.correlation_id,
        )
