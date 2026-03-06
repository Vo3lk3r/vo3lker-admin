from __future__ import annotations

from typing import Any, Callable, List

try:
    from .command_handler import CommandRequest
except ImportError:
    from command_handler import CommandRequest


NextCallable = Callable[[CommandRequest], Any]
MiddlewareCallable = Callable[[CommandRequest, NextCallable], Any]


class MiddlewarePipeline:
    def __init__(self) -> None:
        self._middlewares: List[MiddlewareCallable] = []

    def add(self, middleware: MiddlewareCallable) -> None:
        if not callable(middleware):
            raise TypeError("Middleware must be callable.")
        self._middlewares.append(middleware)

    def execute(self, request: CommandRequest, final_handler: NextCallable) -> Any:
        next_fn = final_handler
        for middleware in reversed(self._middlewares):
            next_fn = self._wrap(middleware, next_fn)
        return next_fn(request)

    @staticmethod
    def _wrap(middleware: MiddlewareCallable, next_fn: NextCallable) -> NextCallable:
        def wrapped(request: CommandRequest) -> Any:
            return middleware(request, next_fn)

        return wrapped
