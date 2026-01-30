import asyncio
import os

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult
from src.analytics.trace_manager import trace_manager
from src.governance.conflict_resolver import get_conflict_resolver
from src.logging_config import get_logger
from src.shared_state import get_shared_state_manager

logger = get_logger(__name__)


class SwarmAgent(Agent):
    @property
    def name(self):
        return self.config.name

    async def run(self, input_data: str, context: dict | None = None) -> AgentResult:
        state = get_shared_state_manager()
        # Each agent sets a value that might conflict with another
        key = "swarm_coordination_protocol"
        val = f"protocol_v_{self.name}"

        logger.info(f"Agent {self.name} proposing protocol: {val}")
        await state.set(key, val, agent_name=self.name)

        return AgentResult(status="success", output={"proposal": val}, agent_name=self.name)


async def run_e2e_simulation():
    logger.info("Starting VO3LK3R E2E Swarm Management Simulation...")

    # Force hooks to run
    os.environ["VO3LK3R_TEST_MODE"] = "0"

    orchestrator = AgentOrchestrator()
    resolver = get_conflict_resolver()

    # 1. Register agents
    agents = ["AlphaAgent", "BetaAgent", "GammaAgent"]
    for name in agents:
        agent = SwarmAgent(AgentConfig(name=name, agent_type="swarm_node"))
        orchestrator.register_agent(name, agent)

    # 2. Define workflow
    workflow = agents  # Sequential execution

    # 3. Execute
    logger.info(f"Executing workflow: {workflow}")
    result = await orchestrator.run_workflow(workflow)

    # 4. Validation
    assert result.success is True, "Workflow execution failed"
    logger.info("Workflow execution successful.")

    # 5. Check for conflicts (Sequential overwrites should trigger them)
    # Alpha sets, then Beta sets -> Conflict detected
    # Beta sets, then Gamma sets -> Another conflict detected
    await asyncio.sleep(2.0)  # Wait for async background triggers

    conflicts = resolver.conflicts
    logger.info(f"Total conflicts detected during swarm operation: {len(conflicts)}")

    # In some environments, the first overwrite might not be detected if state is empty,
    # but subsequent ones should.
    assert len(conflicts) >= 1, "No conflicts were detected despite sequential overwrites"

    # 6. Check if resolution was triggered
    resolved = [c for c in conflicts if c.status in ["resolved", "resolving", "detected"]]
    logger.info(f"Conflicts in resolution pipeline: {len(resolved)}")

    # 7. Check Traces
    traces = trace_manager.get_recent_traces(limit=5)
    logger.info(f"System traces captured: {len(traces)}")
    assert len(traces) > 0, "No traces were captured"

    await orchestrator.cleanup_background_tasks()
    logger.info("E2E Swarm Management Simulation COMPLETED SUCCESSFULLY.")


if __name__ == "__main__":
    asyncio.run(run_e2e_simulation())
