from unittest.mock import MagicMock

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig
from src.agents.smart_retry import SmartRetryAgent


class FailTwiceAgent(Agent):
    """Fails on first two attempts, succeeds on third."""

    def __init__(self):
        super().__init__(AgentConfig(name="fail_twice", agent_type="test", retries=2))
        self.attempts = 0

    async def _execute(self, input_data: dict) -> dict:
        self.attempts += 1
        if self.attempts <= 2:
            raise ValueError("Artificial failure")
        return {"success": True}


@pytest.mark.asyncio
async def test_orchestrator_with_smart_retry(monkeypatch):
    """Verify Orchestrator works with SmartRetryAgent wrappers."""
    # Disable speculation to make attempt counting deterministic
    monkeypatch.setenv("VO3LK3R_DISABLE_SPECULATION", "1")

    orchestrator = AgentOrchestrator()

    # Create an agent that fails twice initially
    inner_agent = FailTwiceAgent()

    # Wrap it with Smart Retry (mocking LLM to simulate "fix")
    mock_llm = MagicMock()
    mock_llm.is_available.return_value = True

    # We need to mock generate_async since SmartRetryAgent calls it
    async def mock_generate_async(*args, **kwargs):
        return {"content": '{"reason": "retry", "new_input": {}}'}

    mock_llm.generate_async = mock_generate_async

    smart_agent = SmartRetryAgent(inner_agent, llm_client=mock_llm)

    # Register the wrapped agent
    orchestrator.register_agent("smart_test", smart_agent)

    # Run
    result = await orchestrator.run_workflow(["smart_test"])

    assert result.success
    assert result.agent_results["smart_test"].status == "success"
    # With speculation disabled and retries=2:
    # 1. Real execution attempt 1 (fails, attempts=1)
    # 2. Real execution attempt 2 (fails, attempts=2)
    # 3. Real execution attempt 3 (succeeds, attempts=3)
    assert inner_agent.attempts == 3
