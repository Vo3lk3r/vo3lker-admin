import json

import pytest

pytest.importorskip("mcp", reason="mcp package not installed; skipping MCP hardening tests")

from src.mcp_server import MAX_REQUEST_LENGTH, consult_finance, consult_legal


@pytest.mark.asyncio
async def test_empty_request_validation():
    """Test that empty requests return a validation error."""
    result_str = await consult_legal("")
    result = json.loads(result_str)

    assert result["status"] == "error"
    assert "empty" in result["error"].lower()


@pytest.mark.asyncio
async def test_long_request_validation():
    """Test that overly long requests return a validation error."""
    long_request = "a" * (MAX_REQUEST_LENGTH + 10)
    result_str = await consult_finance(long_request)
    result = json.loads(result_str)

    assert result["status"] == "error"
    assert "too long" in result["error"].lower()


@pytest.mark.asyncio
async def test_valid_request():
    """Test that a valid request returns success."""
    result_str = await consult_legal("Widerspruch gegen Jobcenter")
    result = json.loads(result_str)

    # The agent returns { "status": "completed", ... }
    assert isinstance(result, dict)
    assert result.get("status") == "completed"
    assert "calculated_deadline" in result
