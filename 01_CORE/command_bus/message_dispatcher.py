from __future__ import annotations

from typing import Any

try:
    from .command_handler import CommandHandler, CommandRequest
    from .middleware_pipeline import MiddlewarePipeline
except ImportError:
    from command_handler import CommandHandler, CommandRequest
    from middleware_pipeline import MiddlewarePipeline


class MessageDispatcher:
    def __init__(self, middleware_pipeline: MiddlewarePipeline) -> None:
        self._pipeline = middleware_pipeline

    def dispatch(self, request: CommandRequest, handler: CommandHandler) -> Any:
        return self._pipeline.execute(request, handler)
