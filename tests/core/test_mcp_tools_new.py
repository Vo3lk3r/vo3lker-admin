import json
import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.mcp_server import (
    execute_workflow,
    get_state_history,
    inspect_state,
    rollback_system_state,
)


@pytest.mark.asyncio
async def test_execute_workflow_success():
    with patch("src.mcp_server.orchestrator") as mock_orchestrator:
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.agent_results = {"finance_ctrl": MagicMock(output="output1")}
        mock_result.error = None
        mock_result.total_duration_seconds = 1.5
        mock_orchestrator.run_workflow = AsyncMock(return_value=mock_result)

        result_json = await execute_workflow(["finance_ctrl"], '{"key": "value"}')
        result = json.loads(result_json)

        assert result["status"] == "success"
        assert result["success"] is True
        assert result["results"]["finance_ctrl"] == "output1"
        assert result["duration"] == 1.5
        mock_orchestrator.run_workflow.assert_called_once()


@pytest.mark.asyncio
async def test_execute_workflow_failure():
    with patch("src.mcp_server.orchestrator") as mock_orchestrator:
        mock_result = MagicMock()
        mock_result.success = False
        mock_result.agent_results = {}
        mock_result.error = "Workflow failed"
        mock_result.total_duration_seconds = 0.5
        mock_orchestrator.run_workflow = AsyncMock(return_value=mock_result)

        result_json = await execute_workflow(["finance_ctrl"])
        result = json.loads(result_json)

        assert result["status"] == "failure"
        assert result["success"] is False
        assert result["error"] == "Workflow failed"


@pytest.mark.asyncio
async def test_inspect_state():
    with patch.dict(os.environ, {"VO3LK3R_MCP_AUTH_TOKEN": "test-token"}), patch(
        "src.mcp_server.orchestrator"
    ) as mock_orchestrator:
        mock_orchestrator.get_state = MagicMock(return_value={"root": {"sub": "value"}})

        result_json = await inspect_state("root.sub", auth_token="test-token")
        result = json.loads(result_json)

        assert result == "value"
        mock_orchestrator.get_state.assert_called_once()


@pytest.mark.asyncio
async def test_get_state_history():
    with patch("src.mcp_server.orchestrator") as mock_orchestrator:
        mock_version = MagicMock()
        mock_version.version = 1
        mock_version.timestamp = "2026-01-24T12:00:00"
        mock_version.agent_name = "test_agent"
        mock_version.key = "test_key"
        mock_version.operation = "set"
        mock_version.change_summary = "changed something"

        mock_orchestrator._state.get_history = MagicMock(return_value=[mock_version])

        result_json = await get_state_history()
        result = json.loads(result_json)

        assert len(result) == 1
        assert result[0]["version"] == 1
        assert result[0]["agent"] == "test_agent"


@pytest.mark.asyncio
async def test_execute_workflow_unauthorized_agent():
    result_json = await execute_workflow(["unauthorized_agent"])
    result = json.loads(result_json)

    assert result["status"] == "error"
    assert "Unauthorized agents requested" in result["error"]


@pytest.mark.asyncio
async def test_inspect_state_sensitive_key():
    with patch("src.mcp_server.STATE_ALLOWLIST_ROOTS", {"secrets"}):
        result_json = await inspect_state("secrets.password")
        result = json.loads(result_json)

    assert "error" in result
    assert "Access to sensitive state denied" in result["error"]


@pytest.mark.asyncio
async def test_inspect_state_redaction():
    with patch("src.mcp_server.STATE_ALLOWLIST_ROOTS", {"public", "api_keys"}), patch(
        "src.mcp_server.orchestrator"
    ) as mock_orchestrator:
        mock_orchestrator.get_state = MagicMock(return_value={"public": "info", "api_keys": "secret_key"})

        result_json = await inspect_state()
        result = json.loads(result_json)

        assert result["public"] == "info"
        assert result["api_keys"] == "REDACTED"


@pytest.mark.asyncio
async def test_rollback_system_state():
    with patch("src.mcp_server.orchestrator") as mock_orchestrator:
        mock_orchestrator._state.rollback = AsyncMock(return_value=True)

        result_json = await rollback_system_state(1)
        result = json.loads(result_json)

        assert result["success"] is True
        assert result["version"] == 1
        mock_orchestrator._state.rollback.assert_called_with(1)
