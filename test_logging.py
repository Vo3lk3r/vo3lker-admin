import structlog

from src.logging_config import configure_logging

configure_logging()
logger = structlog.get_logger()

print("--- Starting Logging Test ---")
logger.info("Test log message", key="value", status="ok")
logger.warning("Test warning", risk="high")
try:
    1 / 0  # noqa: B018
except Exception:
    logger.exception("Test exception", context="testing")
print("--- Finished Logging Test ---")
