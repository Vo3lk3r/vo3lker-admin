import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.mcp_server import _run_agent


@pytest.mark.asyncio
async def test_run_agent_with_hotfix():
    """Test that _run_agent triggers diagnosis and hot-fixing on failure."""
    # 1. Mock a failing agent
    mock_agent_instance = MagicMock()
    mock_agent_instance._execute = MagicMock()
    mock_agent_instance.config = MagicMock()
    mock_agent_instance.config.retries = 0
    mock_agent_instance.config.timeout = 60
    mock_agent_instance.config.name = "failing_agent"
    mock_agent_instance.memory = None

    async def async_fail(*args, **kwargs):
        raise RuntimeError("Config key missing")

    mock_agent_instance._execute.side_effect = async_fail
    mock_agent_class = MagicMock(return_value=mock_agent_instance)

    # 2. Mock Diagnosis Output
    diag_output = {
        "root_cause": "Missing configuration",
        "suggested_fix": "Set hotfix_test_key=true",
        "self_healing_possible": True,
        "action": "config:hotfix_test_key=true",
        "confidence": 0.95,
    }

    # 3. Mock Reconfig Plan Output
    plan_output = {
        "tool_name": "failing_agent",
        "steps": [{"type": "config_update", "action": "config:hotfix_test_key=true"}],
        "safety_check": "Safe config update",
        "estimated_success_rate": 0.9,
    }

    # 4. Mock HotFixEngine Result
    fix_result = {"status": "success", "action": "Updated config key 'hotfix_test_key' to 'True'"}

    async def mock_run_workflow(workflow, initial_state=None, **kwargs):
        if "tool_diagnosis" in workflow:
            res = MagicMock()
            res.success = True
            agent_res = MagicMock()
            agent_res.output = diag_output
            res.agent_results = {"tool_diagnosis": agent_res}
            return res
        elif "dynamic_reconfig" in workflow:
            res = MagicMock()
            res.success = True
            agent_res = MagicMock()
            agent_res.output = plan_output
            res.agent_results = {"dynamic_reconfig": agent_res}
            return res
        else:
            # Return deterministic failure for the primary workflow to avoid
            # invoking full orchestrator internals in this unit test.
            res = MagicMock()
            res.success = False
            failing_res = MagicMock()
            failing_res.error = "Config key missing"
            res.agent_results = {"failing_agent": failing_res}
            res.error = "Config key missing"
            return res

    # 5. Patch everything and run
    fake_orchestrator = SimpleNamespace(_agents={})

    def _register_agent(name, agent_instance, **_kwargs):
        fake_orchestrator._agents[name] = agent_instance

    fake_orchestrator.register_agent = _register_agent
    fake_orchestrator.run_workflow = AsyncMock(side_effect=mock_run_workflow)

    with (
        patch("src.mcp_server.orchestrator", fake_orchestrator),
        patch("src.mcp_server.get_hotfix_engine") as mock_get_engine,
        patch("src.governance.budget_auditor.BudgetAuditor.verify_transaction", new_callable=AsyncMock) as mock_verify,
    ):
        mock_verify.return_value = True
        mock_engine = MagicMock()
        mock_engine.apply_fix = AsyncMock(return_value=fix_result)
        mock_get_engine.return_value = mock_engine

        mock_settings = MagicMock()
        mock_settings.self_healing_enabled = True
        mock_settings.mcp_server_name = "Test Server"

        with patch("src.mcp_server.settings", mock_settings):
            result_str = await _run_agent(mock_agent_class, "failing_agent", "TEST", "request")
            result = json.loads(result_str)

            # 6. Verify results
            assert result["status"] == "failure"
            assert "Config key missing" in result["error"]
            assert result["diagnosis"] == diag_output
            assert result["hot_fix"] == fix_result

            # Verify engine was called with the diagnosis
            mock_engine.apply_fix.assert_called_once_with(diag_output)
