import json
from unittest.mock import patch

import pytest

from src.agents.base import AgentConfig
from src.agents.implementations import DevOpsEngineerAgent, FinanceControllerAgent, LegalNavigatorAgent


@pytest.fixture
def mock_root(tmp_path):
    """Create a mock project root with 01_SYSTEM structure."""
    system_dir = tmp_path / "01_SYSTEM"
    system_dir.mkdir()

    # Registers
    registers = system_dir / "registers"
    registers.mkdir()

    # Base
    base = system_dir / "base"
    base.mkdir()

    # Create legal_cases.csv
    (registers / "legal_cases.csv").write_text(
        "id,title,status,created_at_iso\nTEST-999,Test Case,Active,2026-01-01T00:00:00Z", encoding="utf-8"
    )

    # Create tasks.csv
    (registers / "tasks.csv").write_text(
        "id,title,status,priority,due_date_iso\nTASK-1,Task 1,in_progress,high,2026-02-01", encoding="utf-8"
    )

    # Create CONNECTOR_CONFIG.json
    (base / "CONNECTOR_CONFIG.json").write_text(
        json.dumps({"connectors": {"azure_openai": {}, "github": {}}}), encoding="utf-8"
    )

    return tmp_path


@pytest.fixture
def agent_config():
    return AgentConfig(name="test_agent", agent_type="test")


@pytest.mark.asyncio
async def test_legal_agent_real_lookup(mock_root, agent_config, monkeypatch):
    with (
        patch("src.agents.implementations.settings") as mock_settings,
        patch("src.agents.base.structlog.get_logger") as mock_get_logger,
    ):
        mock_settings.ssot_root = mock_root / "01_SYSTEM"
        # Configure mock logger to handle any args/kwargs
        _ = mock_get_logger.return_value

        # Mock LLM to avoid real API calls and ensure English output for the test
        async def mock_generate_async(*args, **kwargs):
            return {
                "content": "- Retrieve file for TEST-999\n- Review status Active",
                "usage": {"total_tokens": 10},
                "model": "test-model",
            }

        monkeypatch.setattr("src.llm_client.LLMClient.generate_async", mock_generate_async)
        monkeypatch.setattr("src.llm_client.LLMClient.is_available", lambda x: True)

        agent = LegalNavigatorAgent(agent_config)
        result = await agent._execute({"request": "Check status of TEST-999"})

        assert result["related_case"]["id"] == "TEST-999"
        assert result["related_case"]["status"] == "Active"
        assert "Retrieve file for TEST-999" in result["recommended_steps"]


@pytest.mark.asyncio
async def test_finance_agent_budget_check(mock_root, agent_config):
    with patch("src.agents.implementations.settings") as mock_settings:
        mock_settings.ssot_root = mock_root / "01_SYSTEM"
        agent = FinanceControllerAgent(agent_config)

        # Test 1: Active tasks exist (from fixture)
        result = await agent._execute({"request": "Approve invoice 500 EUR"})
        assert result["status"] == "approved"
        assert result["active_project_tasks"] == 1

        # Test 2: High amount
        result = await agent._execute({"request": "Approve invoice 1500 EUR"})
        assert result["status"] == "pending_review"
        assert "requires manual sign-off" in result["approval_reason"]


@pytest.mark.asyncio
async def test_finance_agent_no_active_tasks(mock_root, agent_config):
    # Overwrite tasks.csv to be empty
    (mock_root / "01_SYSTEM" / "registers" / "tasks.csv").write_text(
        "id,title,status,priority,due_date_iso\n", encoding="utf-8"
    )

    with patch("src.agents.implementations.settings") as mock_settings:
        mock_settings.ssot_root = mock_root / "01_SYSTEM"
        agent = FinanceControllerAgent(agent_config)
        result = await agent._execute({"request": "Approve invoice 500 EUR"})

        assert result["active_project_tasks"] == 0
        assert "Warning: No active tasks" in result["approval_reason"]


@pytest.mark.asyncio
async def test_devops_agent_config_check(mock_root, agent_config):
    with patch("src.agents.implementations.settings") as mock_settings:
        mock_settings.ssot_root = mock_root / "01_SYSTEM"
        agent = DevOpsEngineerAgent(agent_config)
        result = await agent._execute({"request": "System status"})

        logs = "\n".join(result["logs"])
        assert "Active Connectors" in logs
        assert "azure_openai" in logs
        assert "github" in logs
