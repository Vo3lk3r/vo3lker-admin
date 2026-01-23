import asyncio
from unittest.mock import MagicMock, patch

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig


# Mock tracer to verify span creation
@pytest.fixture
def mock_tracer():
    with patch("src.agents.base.get_tracer") as mock_get_tracer:
        mock_tracer_instance = MagicMock()
        mock_get_tracer.return_value = mock_tracer_instance

        # Setup span context manager
        mock_span = MagicMock()
        mock_tracer_instance.start_as_current_span.return_value.__enter__.return_value = mock_span

        yield mock_tracer_instance


class MockAgent(Agent):
    def __init__(self, name: str, delay: float = 0.1):
        config = AgentConfig(name=name, agent_type="mock")
        super().__init__(config)
        self.delay = delay

    async def _execute(self, input_data: dict) -> dict:
        # Simulate work
        await asyncio.sleep(self.delay)
        return {"processed": True}


@pytest.mark.asyncio
async def test_concurrent_tracing(mock_tracer):
    """
    Verify that parallel agents create independent tracing spans.
    """
    orchestrator = AgentOrchestrator(max_workers=2)

    agent_a = MockAgent("A", delay=0.1)
    agent_b = MockAgent("B", delay=0.1)

    # Register agents (no dependencies = parallel execution)
    orchestrator.register_agent("A", agent_a)
    orchestrator.register_agent("B", agent_b)

    # We need to patch the tracer on the Agent instances directly
    # because they might have been initialized before the fixture
    agent_a.tracer = mock_tracer
    agent_b.tracer = mock_tracer

    await orchestrator.run_workflow(workflow=["A", "B"])

    # Verify start_as_current_span was called for both agents
    # agent.A and agent.B should be span names
    calls = mock_tracer.start_as_current_span.call_args_list
    span_names = [call.args[0] for call in calls]

    assert "agent.A" in span_names
    assert "agent.B" in span_names

    # Verify that the calls happened (almost) concurrently?
    # Hard to verify timing in mock, but we verified parallel execution in previous test.
    # Here we just ensure spans are created correctly in the async context.
