"""
Tests for Vo3lk3r Logging Specification.

Verifies:
- Log fields (timestamp, level, component, event, run_id, message)
- Run ID correlation
- JSON output format
"""

import dataclasses
import json
import logging
from unittest.mock import patch

import structlog

from src.config import settings
from src.logging_config import configure_logging, get_logger
from src.run_context import run_context


def test_log_contract_fields(capsys):
    """Verify that logs contain all mandatory fields."""
    # Create a modified settings object
    json_settings = dataclasses.replace(settings, log_format="json")

    # Patch the settings used in logging_config
    with patch("src.logging_config.settings", json_settings):
        # Force re-configuration
        structlog.reset_defaults()
        logging.getLogger().handlers = []
        configure_logging()

        logger = get_logger("test_component")

        with run_context("test-run-id-123"):
            logger.info("Test message", event_name="test_event")

    # Capture output
    captured = capsys.readouterr()
    output = captured.out.strip()

    # Debug if empty
    if not output:
        # Fallback to stderr if something went wrong with streams
        output = captured.err.strip()

    assert output, "No log output captured"

    log_entry = json.loads(output)

    assert "timestamp" in log_entry
    assert log_entry["level"] == "info"
    assert log_entry["logger"] == "test_component"

    # Check fields based on restructure_log_event processor
    assert log_entry["message"] == "Test message"
    assert log_entry["event"] == "test_event"
    assert log_entry["run_id"] == "test-run-id-123"


def test_run_id_correlation(capsys):
    """Verify run_id is consistent within a context."""
    json_settings = dataclasses.replace(settings, log_format="json")

    with patch("src.logging_config.settings", json_settings):
        structlog.reset_defaults()
        logging.getLogger().handlers = []
        configure_logging()

        logger = get_logger("test_correlation")

        with run_context() as run_id:
            logger.info("Step 1")
            logger.info("Step 2")

    captured = capsys.readouterr()
    output = captured.out.strip().split("\n")

    # Filter out empty lines
    output = [line for line in output if line]

    assert len(output) >= 2

    log1 = json.loads(output[0])
    log2 = json.loads(output[1])

    assert log1["run_id"] == run_id
    assert log2["run_id"] == run_id
    assert log1["run_id"] != "unknown"
