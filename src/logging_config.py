"""
Structured logging configuration for Vo3lk3r.
"""

import logging
import sys
from typing import Any

import structlog
from opentelemetry import trace

from src.config import settings
from src.run_context import get_run_id


def add_open_telemetry_spans(logger: Any, method_name: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    """
    Add OpenTelemetry trace_id and span_id to the event dict.
    """
    span = trace.get_current_span()
    if span.is_recording():
        ctx = span.get_span_context()
        event_dict["trace_id"] = trace.format_trace_id(ctx.trace_id)
        event_dict["span_id"] = trace.format_span_id(ctx.span_id)
    return event_dict


def add_run_id(logger: Any, method_name: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    """
    Add run_id to the event dict.
    """
    event_dict["run_id"] = get_run_id()
    return event_dict


def restructure_log_event(logger: Any, method_name: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    """
    Restructure event_dict to match Log Contract:
    - Moves original 'event' (message) to 'message'
    - Moves 'event_name' (if present) to 'event'
    - If no 'event_name', uses original 'event' as 'message' and defaults 'event' to 'log' (or keeps it missing if optional, but it's mandatory)
    """
    # structlog puts the positional arg in "event"
    msg = event_dict.pop("event", None)
    if msg:
        event_dict["message"] = msg

    if "event_name" in event_dict:
        event_dict["event"] = event_dict.pop("event_name")
    else:
        # Fallback: if no explicit event name, use the message as event or a default?
        # Spec says event is snake_case identifier.
        # If developer did logger.info("some message"), we have message="some message".
        # We need an event. Let's default to "log_entry" or "unknown".
        # Or maybe the message IS the event if it's short?
        # Let's stick to strict separation:
        if "event" not in event_dict:
            # If we are in this block, we popped "event" to "message".
            # So we need to set "event".
            event_dict["event"] = "log_entry"

    return event_dict


def configure_logging() -> None:
    """
    Configure structlog and standard logging.
    """
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
        add_run_id,
        restructure_log_event,
        add_open_telemetry_spans,
    ]

    structlog.configure(
        processors=shared_processors + [structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    # Configure standard library logging to use structlog
    if settings.app_env == "prod" or getattr(settings, "log_format", "text") == "json":
        formatter_processors = [
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ]
    else:
        formatter_processors = [
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.dev.ConsoleRenderer(),
        ]

    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=formatter_processors,
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    # Remove existing handlers to avoid duplication
    if root_logger.handlers:
        for h in root_logger.handlers:
            root_logger.removeHandler(h)

    root_logger.addHandler(handler)

    # NEW: Add RotatingFileHandler to logs/vo3lkr.log
    from logging.handlers import RotatingFileHandler

    log_dir = settings.repo_root / "logs"
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / "vo3lkr.log"

    # Always use JSON for file logs to ensure machine readability
    file_formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
    )

    file_handler = RotatingFileHandler(log_file, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8")
    file_handler.setFormatter(file_formatter)
    root_logger.addHandler(file_handler)

    root_logger.setLevel(settings.log_level.upper())

    # Silence some noisy libraries if needed
    logging.getLogger("urllib3").setLevel(logging.WARNING)


def get_logger(name: str, level: int = logging.INFO) -> Any:
    """
    Get a configured structlog logger.

    Returns a structlog.stdlib.BoundLogger which wraps a standard logger.
    """
    # Ensure logging is configured (idempotent-ish if called multiple times,
    # but strictly we rely on main entry points calling configure_logging)
    # For tests/scripts that might just call get_logger:
    if not logging.getLogger().handlers:
        configure_logging()

    # Set level on underlying standard logger
    logging.getLogger(name).setLevel(level)
    return structlog.get_logger(name)


def set_log_level(logger: logging.Logger, level: int) -> None:
    """
    Update logger and stdout handler level.
    Useful for toggling verbose mode in CLI tools.
    """
    logger.setLevel(level)
    for handler in logger.handlers:
        if isinstance(handler, logging.StreamHandler) and handler.stream == sys.stdout:
            handler.setLevel(level)
