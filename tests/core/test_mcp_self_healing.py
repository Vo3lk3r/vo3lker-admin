import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agents import AutonomousToolDiagnosisAgent
from src.mcp_server import _run_agent, diagnose_mcp_failure


@pytest.mark.asyncio
async def test_run_agent_with_diagnosis():
    """Test that _run_agent triggers diagnosis on failure."""
    # Mock a failing agent
    mock_agent_instance = MagicMock()
    mock_agent_instance._execute = MagicMock()
    mock_agent_instance.config = MagicMock()
    mock_agent_instance.config.retries = 0
    mock_agent_instance.config.timeout = 60
    mock_agent_instance.config.name = "failing_agent"
    mock_agent_instance.memory = None

    async def async_fail(*args, **kwargs):
        raise RuntimeError("Tool failed unexpectedly")

    mock_agent_instance._execute.side_effect = async_fail
    mock_agent_class = MagicMock(return_value=mock_agent_instance)

    # Mock the diagnosis agent result
    diag_output = {
        "root_cause": "Test failure",
        "suggested_fix": "Fix it",
        "self_healing_possible": True,
        "action": "Retry",
        "confidence": 0.9,
    }

    # We need to mock the orchestrator.run_workflow for the diagnosis call
    # instead of mocking the agent class directly because _run_agent calls
    # orchestrator.run_workflow(["tool_diagnosis"], ...)

    async def mock_run_workflow(workflow, initial_state=None, **kwargs):
        if "tool_diagnosis" in workflow:
            # Return a successful workflow result for diagnosis
            res = MagicMock()
            res.success = True
            agent_res = MagicMock()
            agent_res.output = diag_output
            res.agent_results = {"tool_diagnosis": agent_res}
            return res
        else:
            # Return deterministic failure for primary workflow; keep this
            # test focused on diagnosis integration path.
            res = MagicMock()
            res.success = False
            failing_res = MagicMock()
            failing_res.error = "Tool failed unexpectedly"
            res.agent_results = {"failing_agent": failing_res}
            res.error = "Tool failed unexpectedly"
            return res

    fake_orchestrator = SimpleNamespace(_agents={})

    def _register_agent(name, agent_instance, **_kwargs):
        fake_orchestrator._agents[name] = agent_instance

    fake_orchestrator.register_agent = _register_agent
    fake_orchestrator.run_workflow = AsyncMock(side_effect=mock_run_workflow)

    with patch("src.mcp_server.orchestrator", fake_orchestrator):
        # Create a mock settings object that mimics the real one
        mock_settings = MagicMock()
        mock_settings.self_healing_enabled = True
        mock_settings.mcp_server_name = "Test Server"

        with patch("src.mcp_server.settings", mock_settings):
            result_str = await _run_agent(mock_agent_class, "failing_agent", "TEST", "request")
            result = json.loads(result_str)

            assert result["status"] == "failure"
            assert "Tool failed unexpectedly" in result["error"]
            assert result["diagnosis"] == diag_output


@pytest.mark.asyncio
async def test_diagnose_mcp_failure_tool():
    """Test the diagnose_mcp_failure tool directly."""
    diag_output = {
        "root_cause": "Direct diagnosis test",
        "suggested_fix": "N/A",
        "self_healing_possible": False,
        "action": "None",
        "confidence": 1.0,
    }

    with patch("src.mcp_server._run_agent") as mock_run:
        mock_run.return_value = json.dumps(diag_output)

        result_str = await diagnose_mcp_failure(
            tool_name="test_tool", error_message="Something went wrong", context_json='{"key": "val"}'
        )

        result = json.loads(result_str)
        assert result == diag_output
        mock_run.assert_called_once()
        args = mock_run.call_args
        assert args[0][0] == AutonomousToolDiagnosisAgent
        assert args[0][1] == "tool_diagnosis"
        assert args[0][2] == "TOOL_DIAGNOSIS"
        assert args[0][3] == "Something went wrong"
        assert args[1]["context"]["tool_name"] == "test_tool"
        assert args[1]["context"]["error_context"] == {"key": "val"}
