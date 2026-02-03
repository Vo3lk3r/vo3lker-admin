import asyncio

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult


class MockAgent(Agent):
    def __init__(self, name: str, delay: float = 0.1, fail: bool = False):
        config = AgentConfig(name=name, agent_type="mock")
        super().__init__(config)
        self.delay = delay
        self.fail = fail
        self.run_count = 0

    async def run(self, input_data: dict) -> AgentResult:
        self.run_count += 1
        await asyncio.sleep(self.delay)
        if self.fail:
            return AgentResult(
                agent_name=self.config.name,
                status="failure",
                output={},
                duration_seconds=self.delay,
                error="Simulated failure",
            )
        return AgentResult(
            agent_name=self.config.name, status="success", output={"processed": True}, duration_seconds=self.delay
        )


@pytest.mark.asyncio
async def test_parallel_execution():
    """
    Test parallel execution of independent agents.

    Graph:
    A (0.2s) --> B (0.2s)
             --> C (0.2s)
             --> D (0.2s)

    Sequential time: 0.2 + 0.2 + 0.2 + 0.2 = 0.8s
    Parallel time:   0.2 (A) + 0.2 (B,C,D in parallel) = 0.4s
    """
    orchestrator = AgentOrchestrator(max_workers=4)

    agent_a = MockAgent("A", delay=0.2)
    agent_b = MockAgent("B", delay=0.2)
    agent_c = MockAgent("C", delay=0.2)
    agent_d = MockAgent("D", delay=0.2)

    orchestrator.register_agent("A", agent_a)
    orchestrator.register_agent("B", agent_b, depends_on=["A"])
    orchestrator.register_agent("C", agent_c, depends_on=["A"])
    orchestrator.register_agent("D", agent_d, depends_on=["A"])

    import time

    start = time.time()
    result = await orchestrator.run_workflow(workflow=["A", "B", "C", "D"])
    duration = time.time() - start

    assert result.success
    assert len(result.agent_results) == 4

    # Check if B, C, D ran in parallel (should be significantly faster than sequential)
    # Allow some overhead buffer (0.6s is safe upper bound for parallel, sequential would be >0.8s)
    print(f"Workflow duration: {duration:.3f}s")
    assert duration < 0.7, "Agents did not run in parallel"


@pytest.mark.asyncio
async def test_failure_propagation():
    """
    Test that failure in upstream agent stops downstream agents.

    A (fail) --> B (should skip)
    """
    orchestrator = AgentOrchestrator()
    agent_a = MockAgent("A", fail=True)
    agent_b = MockAgent("B")

    orchestrator.register_agent("A", agent_a)
    orchestrator.register_agent("B", agent_b, depends_on=["A"])

    result = await orchestrator.run_workflow(workflow=["A", "B"])

    assert not result.success
    assert result.agent_results["A"].status == "failure"
    # PHASE 110 Fix: B might be in agent_results if it was skipped (status="skipped")
    # Instead of checking for absence, we check that it didn't run and has skip status
    if "B" in result.agent_results:
        assert result.agent_results["B"].status == "skipped"
        assert result.agent_results["B"].duration_seconds == 0.0

    assert agent_b.run_count == 0  # Crucially, the agent's run() was never called
