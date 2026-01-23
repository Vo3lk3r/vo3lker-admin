from unittest.mock import patch

import pytest

from src.agents.base import AgentConfig
from src.agents.implementations import AutopilotAgent, ComplianceAgent


@pytest.mark.asyncio
async def test_autopilot_agent_wrapper():
    """Verify AutopilotAgent calls run_automation correctly in executor."""
    config = AgentConfig(name="autopilot", agent_type="AUTOPILOT")
    agent = AutopilotAgent(config)

    input_data = {"input_path": "data/test_input.txt", "output_dir": "output/test", "dry_run": True}

    # Mock the synchronous run_automation function
    with patch("src.agents.implementations.run_automation") as mock_run:
        mock_run.return_value = 0  # Success exit code

        result = await agent.run(input_data)

        assert result.status == "success"
        assert result.output["exit_code"] == 0

        # Verify it was called with correct args
        mock_run.assert_called_once()
        _, kwargs = mock_run.call_args
        assert kwargs["input_path_str"] == "data/test_input.txt"
        assert kwargs["output_dir_str"] == "output/test"
        assert kwargs["dry_run"] is True


@pytest.mark.asyncio
async def test_compliance_agent_wrapper():
    """Verify ComplianceAgent calls run_compliance_snapshot correctly in executor."""
    config = AgentConfig(name="compliance", agent_type="COMPLIANCE")
    agent = ComplianceAgent(config)

    input_data = {"from_date": "2026-01-01", "to_date": "2026-01-31", "output_dir": "output/compliance", "zip": True}

    # Mock the synchronous run_compliance_snapshot function
    with patch("src.agents.implementations.run_compliance_snapshot") as mock_run:
        mock_run.return_value = 0  # Success exit code

        result = await agent.run(input_data)

        assert result.status == "success"
        assert result.output["exit_code"] == 0

        # Verify call args
        mock_run.assert_called_once()
        _, kwargs = mock_run.call_args
        assert kwargs["from_date"] == "2026-01-01"
        assert kwargs["to_date"] == "2026-01-31"
        assert kwargs["out_dir_str"] == "output/compliance"
        assert kwargs["zip_enabled"] is True


@pytest.mark.asyncio
async def test_autopilot_agent_failure():
    """Verify AutopilotAgent handles failure exit codes."""
    config = AgentConfig(name="autopilot", agent_type="AUTOPILOT")
    agent = AutopilotAgent(config)

    with patch("src.agents.implementations.run_automation") as mock_run:
        mock_run.return_value = 1  # Failure code

        result = await agent.run({"input_path": "bad"})

        assert result.status == "failure"
        assert "Automation failed with exit code 1" in result.error
