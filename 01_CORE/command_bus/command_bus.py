from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Union

try:
    from .command_handler import CommandRequest, CommandResult
    from .command_registry import CommandRegistry
    from .command_router import CommandRouter, CommandValidator
    from .error_handler import ErrorHandler
    from .event_bridge import EventBridge
    from .message_dispatcher import MessageDispatcher
    from .middleware_pipeline import MiddlewareCallable, MiddlewarePipeline
    from .priority_scheduler import PriorityScheduler
    from .queue_manager import QueueManager
except ImportError:
    from command_handler import CommandRequest, CommandResult
    from command_registry import CommandRegistry
    from command_router import CommandRouter, CommandValidator
    from error_handler import ErrorHandler
    from event_bridge import EventBridge
    from message_dispatcher import MessageDispatcher
    from middleware_pipeline import MiddlewareCallable, MiddlewarePipeline
    from priority_scheduler import PriorityScheduler
    from queue_manager import QueueManager


class CommandBus:
    def __init__(self, log_file: Optional[Union[str, Path]] = None) -> None:
        self.registry = CommandRegistry()
        self.router = CommandRouter(self.registry)
        self.pipeline = MiddlewarePipeline()
        self.dispatcher = MessageDispatcher(self.pipeline)
        self.queue_manager = QueueManager()
        self.scheduler = PriorityScheduler(self.queue_manager)
        self.events = EventBridge()
        self.logger = self._build_logger(log_file)
        self.error_handler = ErrorHandler(self.logger)

    def register_command(
        self,
        command_name: str,
        handler,
        validator: Optional[CommandValidator] = None,
    ) -> None:
        self.registry.register(command_name, handler)
        if validator is not None:
            self.router.register_validator(command_name, validator)
        self.logger.info("Registered command: %s", command_name)

    def use_middleware(self, middleware: MiddlewareCallable) -> None:
        self.pipeline.add(middleware)
        self.logger.info("Registered middleware: %s", getattr(middleware, "__name__", "anonymous"))

    def submit_command(self, command: Union[CommandRequest, Dict[str, Any]]) -> CommandRequest:
        request = self._coerce_request(command)
        self.scheduler.submit(request)
        self.events.emit("command_queued", request)
        self.logger.info(
            "Queued command '%s' (priority=%s, correlation_id=%s)",
            request.name,
            request.priority,
            request.correlation_id,
        )
        return request

    def process_next(self) -> Optional[CommandResult]:
        request = self.scheduler.next_command()
        if request is None:
            return None
        return self.execute(request)

    def run_pending(self, max_commands: Optional[int] = None) -> Iterable[CommandResult]:
        processed = 0
        while not self.queue_manager.is_empty():
            if max_commands is not None and processed >= max_commands:
                break
            result = self.process_next()
            if result is None:
                break
            processed += 1
            yield result

    def execute(self, command: Union[CommandRequest, Dict[str, Any]]) -> CommandResult:
        request = self._coerce_request(command)
        is_valid, validation_error = self.router.validate(request)
        if not is_valid:
            result = CommandResult(
                success=False,
                command=request.name,
                error=validation_error,
                correlation_id=request.correlation_id,
            )
            self.logger.warning("Validation failed for '%s': %s", request.name, validation_error)
            self.events.emit("validation_failed", {"request": request, "result": result})
            return result

        self.events.emit("before_dispatch", request)
        try:
            handler = self.router.route(request)
            output = self.dispatcher.dispatch(request, handler)
            result = CommandResult(
                success=True,
                command=request.name,
                result=output,
                correlation_id=request.correlation_id,
            )
            self.logger.info("Executed command '%s' successfully.", request.name)
            self.events.emit("after_dispatch", {"request": request, "result": result})
            return result
        except Exception as exc:
            result = self.error_handler.handle(request, exc)
            self.events.emit("dispatch_error", {"request": request, "result": result})
            return result

    @staticmethod
    def _coerce_request(command: Union[CommandRequest, Dict[str, Any]]) -> CommandRequest:
        if isinstance(command, CommandRequest):
            return command
        if not isinstance(command, dict):
            raise TypeError("Command must be a CommandRequest or a command dictionary.")
        return CommandRequest(
            name=command.get("name", ""),
            payload=command.get("payload", {}),
            priority=int(command.get("priority", 100)),
            correlation_id=command.get("correlation_id"),
            metadata=command.get("metadata", {}),
        )

    @staticmethod
    def _build_logger(log_file: Optional[Union[str, Path]]) -> logging.Logger:
        target = Path(log_file) if log_file else Path(__file__).with_name("command_bus.log")
        target.parent.mkdir(parents=True, exist_ok=True)
        logger = logging.getLogger("vo3lkr.command_bus")
        logger.setLevel(logging.INFO)
        if not any(
            isinstance(handler, logging.FileHandler) and Path(handler.baseFilename) == target
            for handler in logger.handlers
        ):
            handler = logging.FileHandler(target, encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        logger.propagate = False
        return logger
