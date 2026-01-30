import asyncio
import logging
import time

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult
from src.shared_state import get_shared_state_manager

logger = logging.getLogger(__name__)


class MockAgent(Agent):
    async def run(self, input_data: dict) -> AgentResult:
        # Check if we should delay (for testing parallelism)
        # Look for specific delay key first, then fallback to "delay"
        delay_key = f"{self.config.name}_delay"
        delay = input_data.get(delay_key, input_data.get("delay", 0.5))

        await asyncio.sleep(delay)

        return AgentResult(
            agent_name=self.config.name,
            status="success",
            output={"processed": True, "agent": self.config.name},
            duration_seconds=delay,
        )


import pytest


@pytest.mark.asyncio
async def test_parallel_execution():
    """
    Validates that independent agents run in parallel.
    Workflow:
    A (0.5s)
    B (0.5s)
    C (depends on A, 0.1s)

    Total time should be approx 0.6s (max(A, B) + C wait? No, C depends on A).
    Wait, if A and B are independent:
    A starts at T=0, ends T=0.5
    B starts at T=0, ends T=0.5
    C starts at T=0, waits for A, runs at T=0.5, ends T=0.6.

    Total workflow time should be ~0.6s.
    If sequential: A(0.5) + B(0.5) + C(0.1) = 1.1s.
    """
    orchestrator = AgentOrchestrator()

    # Register agents
    orchestrator.register_agent("A", MockAgent(AgentConfig(name="A", agent_type="mock")))
    orchestrator.register_agent("B", MockAgent(AgentConfig(name="B", agent_type="mock")))
    orchestrator.register_agent("C", MockAgent(AgentConfig(name="C", agent_type="mock")))

    # Set dependencies: C -> A. B is independent.
    orchestrator._agents["C"].depends_on = ["A"]

    # Register delays in shared state for each agent
    state_manager = get_shared_state_manager()
    await state_manager.set("A_delay", 0.5)
    await state_manager.set("B_delay", 0.5)
    await state_manager.set("C_delay", 0.1)

    # Start timing just before workflow execution
    start_time = time.time()
    result = await orchestrator.run_workflow(
        ["A", "B", "C"], initial_state={"A_delay": 0.5, "B_delay": 0.5, "C_delay": 0.1}
    )
    # Use the orchestrator's internal timing which is more accurate for the workflow
    duration = result.total_duration_seconds

    print(f"Workflow finished in {duration:.2f}s (Internal Timing)")

    # threshold: max(A, B) + C = 0.5 + 0.1 = 0.6.
    # Add 0.3s for overhead (state, discovery, etc.)
    assert duration < 0.9, f"Execution took too long ({duration:.2f}s). Expected < 0.9s for parallel."


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    success = asyncio.run(test_parallel_execution())
    if not success:
        exit(1)
