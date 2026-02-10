"""
Structured logging configuration for Vo3lk3r.
"""

import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

try:
    import structlog
except ImportError:
    structlog = None
try:
    from opentelemetry import trace
except ImportError:
    trace = None

from src.config import settings
from src.run_context import get_run_id

_LOGGING_CONFIGURED = False


def add_open_telemetry_spans(logger: Any, method_name: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    """
    Add OpenTelemetry trace_id and span_id to the event dict.
    """
    if not trace:
        return event_dict

    span = trace.get_current_span()
    if span.is_recording():
        ctx = span.get_span_context()
        event_dict["trace_id"] = trace.format_trace_id(ctx.trace_id)
        event_dict["span_id"] = trace.format_span_id(ctx.span_id)
    return event_dict


def add_run_id(logger: Any, method_name: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    """
    Add run_id to the event dict.
    If unknown, we just report 'unknown' rather than force-setting a global.
    This prevents run_id leakage across tests or unrelated tasks in the same thread.
    """
    run_id = get_run_id()
    event_dict["run_id"] = run_id
    event_dict.setdefault("correlation_id", run_id)
    event_dict["log_schema_version"] = "1.1.1"
    return event_dict


def mask_secrets(logger: Any, method_name: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    """
    Mask sensitive keys in the event dict to prevent accidental leakage in logs.
    """
    sensitive_keys = {
        "api_key",
        "secret",
        "password",
        "token",
        "auth",
        "credentials",
        "stripe_api_key",
        "openai_api_key",
        "azure_openai_api_key",
        "telegram_bot_token",
    }
    for key in event_dict:
        if any(sk in key.lower() for sk in sensitive_keys):
            event_dict[key] = "********"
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


def _dedupe_handlers(root_logger: logging.Logger) -> None:
    seen: set[tuple[str, str]] = set()
    for handler in list(root_logger.handlers):
        key: tuple[str, str]
        if isinstance(handler, logging.StreamHandler):
            key = ("stream", str(getattr(handler, "stream", "")))
        elif isinstance(handler, logging.handlers.RotatingFileHandler):
            key = ("file", str(getattr(handler, "baseFilename", "")))
        else:
            key = ("type", handler.__class__.__name__)

        if key in seen:
            root_logger.removeHandler(handler)
        else:
            seen.add(key)


def configure_logging(force: bool = False) -> None:
    """
    Configure structlog and standard logging.
    """
    global _LOGGING_CONFIGURED
    if _LOGGING_CONFIGURED and not force and logging.getLogger().handlers:
        return

    if not structlog:
        logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        _LOGGING_CONFIGURED = True
        return

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
        mask_secrets,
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
        for h in list(root_logger.handlers):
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

    # On Windows, multi-process rotation is problematic.
    # We use a process-specific log file if we detect potential conflicts or just use a larger limit.
    log_suffix = ""
    if os.name == "nt":
        # Check if we should use unique logs per process to avoid PermissionError on rotation
        log_suffix = f".{os.getpid()}"

    log_file = log_dir / f"vo3lkr{log_suffix}.log"

    file_handler = RotatingFileHandler(log_file, maxBytes=20 * 1024 * 1024, backupCount=5, encoding="utf-8")
    file_handler.setFormatter(file_formatter)
    root_logger.addHandler(file_handler)

    _dedupe_handlers(root_logger)
    root_logger.setLevel(settings.log_level.upper())

    # Enforce log retention (best-effort cleanup)
    _cleanup_old_logs(log_dir, settings.log_retention_days)

    # Silence some noisy libraries if needed
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    _LOGGING_CONFIGURED = True


def _cleanup_old_logs(log_dir: Path, retention_days: int) -> None:
    if retention_days <= 0:
        return

    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
    for path in log_dir.glob("vo3lkr*.log*"):
        try:
            mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
            if mtime < cutoff:
                path.unlink()
        except OSError:
            # Best-effort cleanup; logging should not fail because of retention.
            continue


def get_logger(name: str, level: int = logging.INFO) -> Any:
    """
    Get a configured logger.
    """
    if not structlog:
        logger = logging.getLogger(name)
        logger.setLevel(level)
        return logger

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
