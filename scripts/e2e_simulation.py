import asyncio
import logging
import sys
from unittest.mock import MagicMock

# Adjust path to include src
sys.path.append(".")

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig
from src.agents.smart_retry import SmartRetryAgent
from src.cost_control import get_token_budget

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("e2e_sim")


class MockAgent(Agent):
    """Simple mock agent."""

    def __init__(self, name: str, fails: bool = False):
        super().__init__(AgentConfig(name=name, agent_type="mock"))
        self.fails = fails
        self.attempts = 0

    async def _execute(self, input_data: dict) -> dict:
        self.attempts += 1
        logger.info(f"[{self.config.name}] Executing attempt {self.attempts}...")

        if self.fails and self.attempts == 1:
            raise ValueError("Simulated failure for retry testing")

        return {"status": "done", "attempts": self.attempts}


async def run_simulation():
    logger.info(">>> STARTING E2E SIMULATION <<<")

    # 1. Setup Budget
    budget = get_token_budget()
    budget.reset()
    budget.set_limit(1000)
    logger.info(f"Budget initialized: {budget.get_status()}")

    # 2. Setup Orchestrator
    orchestrator = AgentOrchestrator()

    # 3. Create Agents
    # Agent A: Requires Approval
    agent_a = MockAgent("agent_approval")
    orchestrator.register_agent("agent_approval", agent_a, requires_approval=True)

    # Agent B: Flaky (wrapped in SmartRetry)
    # Mock LLM for SmartRetry to avoid real API calls
    mock_llm = MagicMock()
    mock_llm.is_available.return_value = True
    # Return a fix suggestion
    mock_llm.generate.return_value = {"content": '{"reason": "Simulated fix", "new_input": {"fixed": true}}'}

    inner_agent_b = MockAgent("agent_retry", fails=True)
    smart_agent_b = SmartRetryAgent(inner_agent_b, llm_client=mock_llm)

    orchestrator.register_agent("agent_retry", smart_agent_b, depends_on=["agent_approval"])

    # 4. Start Workflow in background task
    logger.info("Launching workflow...")
    workflow_task = asyncio.create_task(orchestrator.run_workflow(["agent_approval", "agent_retry"]))

    # 5. Simulate Operator Interaction (Approval)
    logger.info("Waiting 2s before checking for approval requests...")
    await asyncio.sleep(2)

    # Check state
    _state = orchestrator.get_state()
    # In a real app we'd query the DB or API, here we peek at internal state/logs or just assume
    # The orchestrator should be waiting now.

    logger.info("Approving 'agent_approval'...")
    approved = orchestrator.approve_agent("agent_approval")
    if approved:
        logger.info("Approval signal sent successfully.")
    else:
        logger.error("Failed to approve agent (maybe not waiting?)")

    # 6. Wait for completion
    result = await workflow_task

    # 7. Verification
    logger.info("-" * 40)
    logger.info(f"Workflow Success: {result.success}")
    logger.info(f"Execution Order: {result.execution_order}")

    for name, res in result.agent_results.items():
        logger.info(f"Result [{name}]: Status={res.status}, Output={res.output}")

    # Check Retry Logic
    if inner_agent_b.attempts == 2:
        logger.info("✅ SmartRetryAgent correctly retried the inner agent.")
    else:
        logger.error(f"❌ SmartRetryAgent failed verification. Attempts: {inner_agent_b.attempts}")

    logger.info(">>> SIMULATION COMPLETE <<<")


if __name__ == "__main__":
    asyncio.run(run_simulation())
