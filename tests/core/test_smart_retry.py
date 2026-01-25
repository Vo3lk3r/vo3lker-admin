from unittest.mock import MagicMock

import pytest

from src.agents.base import Agent, AgentConfig
from src.agents.smart_retry import SmartRetryAgent


class FlakyAgent(Agent):
    """An agent that fails unless input has 'fixed=True'."""

    def __init__(self):
        super().__init__(AgentConfig(name="flaky", agent_type="test", retries=1, retry_delay=0.01))

    async def _execute(self, input_data: dict) -> dict:
        if not input_data.get("fixed"):
            raise ValueError("Invalid input: missing 'fixed' flag")
        return {"status": "ok"}


@pytest.mark.asyncio
async def test_smart_retry_success():
    """Verify that SmartRetryAgent fixes the input and succeeds."""

    # Mock LLM Client
    mock_llm = MagicMock()
    mock_llm.is_available.return_value = True

    # Mock the response to suggest adding "fixed=True"
    async def mock_gen(*args, **kwargs):
        return {"content": '```json\n{"reason": "Input missing required flag", "new_input": {"fixed": true}}\n```'}

    mock_llm.generate_async.side_effect = mock_gen

    # Setup agents
    inner = FlakyAgent()
    smart_agent = SmartRetryAgent(inner, llm_client=mock_llm)

    # Run with bad input
    result = await smart_agent.run({"fixed": False})

    # Assertions
    assert result.status == "success"
    assert result.retries_used == 1  # Should succeed on second attempt

    # Verify LLM was called with error info
    call_args = mock_llm.generate_async.call_args
    assert call_args is not None
    user_prompt = call_args.kwargs["user_prompt"]
    assert "Invalid input: missing 'fixed' flag" in user_prompt


@pytest.mark.asyncio
async def test_smart_retry_failure():
    """Verify behavior when correction fails or max retries exceeded."""

    # Mock LLM to return useless correction
    mock_llm = MagicMock()
    mock_llm.is_available.return_value = True

    async def mock_gen_fail(*args, **kwargs):
        return {
            "content": '{"reason": "dunno", "new_input": {}}'  # No actual fix
        }

    mock_llm.generate_async.side_effect = mock_gen_fail

    inner = FlakyAgent()
    smart_agent = SmartRetryAgent(inner, llm_client=mock_llm)

    result = await smart_agent.run({"fixed": False})

    assert result.status == "failure"
    assert "Invalid input" in result.error
    assert result.retries_used == 1  # 1 retry attempted
