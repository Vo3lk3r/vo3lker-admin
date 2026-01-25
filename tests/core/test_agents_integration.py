from unittest.mock import patch

import pytest

from src.agents.base import AgentConfig
from src.agents.implementations import FinanceControllerAgent, LegalNavigatorAgent


@pytest.fixture
def mock_llm_client():
    with patch("src.agents.implementations.LLMClient") as mock_class:
        mock_instance = mock_class.return_value
        mock_instance.is_available.return_value = True

        async def mock_gen(*args, **kwargs):
            return {
                "content": "Mocked LLM Response",
                "usage": {"total_tokens": 10},
                "model": "mock-model",
            }

        mock_instance.generate_async.side_effect = mock_gen
        yield mock_instance


@pytest.mark.asyncio
async def test_legal_navigator_memory_integration(mock_llm_client):
    """Verify LegalNavigatorAgent integrates memory context into prompt."""
    config = AgentConfig(name="test_legal", agent_type="LEGAL_NAVIGATOR")
    agent = LegalNavigatorAgent(config)

    input_data = {
        "request": "Check status of case 123",
        "memory_context": ["Memory 1: Case 123 is urgent", "Memory 2: Deadline tomorrow"],
    }

    result = await agent.run(input_data)

    assert result.status == "success"

    # Verify LLM was called
    assert mock_llm_client.generate_async.called

    # Verify memory context was injected into the prompt
    # We need to check the call args of generate_async
    call_args = mock_llm_client.generate_async.call_args
    user_prompt = call_args.kwargs["user_prompt"]

    assert "Memory 1: Case 123 is urgent" in user_prompt
    assert "Memory 2: Deadline tomorrow" in user_prompt
    assert "Mocked LLM Response" in result.output["assessment"]


@pytest.mark.asyncio
async def test_finance_controller_logic(mock_llm_client):
    """Verify FinanceControllerAgent logic for amount extraction and approval."""
    config = AgentConfig(name="test_finance", agent_type="FINANCE_CONTROLLER")
    agent = FinanceControllerAgent(config)

    # Test case: Amount under limit
    input_data = {"request": "Approve invoice for 500.00 EUR for office supplies"}

    # We need to ensure settings.ssot_root is mocked if read_register is called
    # But read_register is imported in implementations.py
    with patch("src.agents.implementations.read_register") as mock_read:
        # Mock active tasks to avoid "No active tasks" warning
        mock_read.return_value = [{"status": "in_progress"}]

        result = await agent.run(input_data)

    assert result.status == "success"
    assert result.output["detected_amount"] == 500.0
    assert result.output["status"] == "approved"

    # Test case: Amount over limit (default 1000.0)
    input_data_high = {"request": "Approve invoice for 1500.00 EUR"}

    with patch("src.agents.implementations.read_register") as mock_read:
        mock_read.return_value = [{"status": "in_progress"}]
        result_high = await agent.run(input_data_high)

    assert result_high.output["detected_amount"] == 1500.0
    assert result_high.output["status"] == "pending_review"
