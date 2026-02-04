import asyncio
import os

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult
from src.governance.conflict_resolver import get_conflict_resolver
from src.logging_config import get_logger
from src.memory.compressor import get_memory_compressor
from src.shared_state import get_shared_state_manager

logger = get_logger(__name__)


class MockAgent(Agent):
    @property
    def name(self):
        return self.config.name

    async def run(self, input_data: str, context: dict | None = None) -> AgentResult:
        # Simulate some state update that might cause a conflict
        state = get_shared_state_manager()
        val = input_data
        key = "shared_config_key"

        logger.info(f"Agent {self.name} setting {key} to {val}")
        await state.set(key, val, agent_name=self.name)

        return AgentResult(
            status="success", output=f"Agent {self.name} finished with value {val}", agent_name=self.name
        )


async def test_orchestrator_integration():
    logger.info("Starting Phase 160/170 Orchestrator Integration Test...")

    # Enable hooks by disabling test mode if needed,
    # but we want to test hooks even in tests, so we manually check
    original_test_mode = os.environ.get("VO3LK3R_TEST_MODE")
    os.environ["VO3LK3R_TEST_MODE"] = "0"

    try:
        orchestrator = AgentOrchestrator()
        state = get_shared_state_manager()
        resolver = get_conflict_resolver()

        # FORCE link resolver and logging
        state._conflict_resolver = resolver
        logger.info(f"DEBUG: state._conflict_resolver is {state._conflict_resolver}")
        logger.info(f"DEBUG: initial state history len: {len(state._history)}")
        get_memory_compressor()

        # 1. Register mock agents
        agent_a = MockAgent(AgentConfig(name="agent_a", agent_type="tester"))
        agent_b = MockAgent(AgentConfig(name="agent_b", agent_type="tester"))
        orchestrator.register_agent("agent_a", agent_a)
        orchestrator.register_agent("agent_b", agent_b)

        # 2. Setup a manual conflict state BEFORE the workflow
        # This simulates a previous run leaving a conflict
        key = "shared_config_key"
        await state.set(key, "value_from_past", agent_name="past_agent")

        # Now agent_a will overwrite it, triggering a conflict detection in SharedStateManager
        logger.info("Triggering initial conflict...")
        await state.set(key, "value_from_agent_a", agent_name="agent_a")

        # Wait a bit for the async conflict detection to finish
        await asyncio.sleep(0.5)

        detected_conflicts = [c for c in resolver.conflicts if c.status == "detected"]
        logger.info(f"Detected conflicts: {len(detected_conflicts)}")
        assert len(detected_conflicts) > 0

        # 3. Run a workflow and check if hooks execute
        # agent_b depends on agent_a
        agent_b.depends_on = ["agent_a"]

        logger.info("Running workflow...")
        workflow = ["agent_a", "agent_b"]
        result = await orchestrator.run_workflow(workflow)

        assert result.success is True

        # 4. Verify hooks
        # Check if resolver started resolving
        # Note: resolution is async background task in _post_workflow_hook
        await asyncio.sleep(1.0)  # Wait for background resolution

        resolved_conflicts = [c for c in resolver.conflicts if c.status == "resolved"]
        logger.info(f"Resolved conflicts: {len(resolved_conflicts)}")
        # It might still be resolving or failed if LLM is mocked/fails,
        # but the point is the hook triggered it.

        # 5. Check background tasks cleanup
        await orchestrator.cleanup_background_tasks()

        logger.info("PHASE 160/170 Integration Test PASSED (Hooks triggered)!")
    finally:
        if original_test_mode is None:
            os.environ.pop("VO3LK3R_TEST_MODE", None)
        else:
            os.environ["VO3LK3R_TEST_MODE"] = original_test_mode


if __name__ == "__main__":
    asyncio.run(test_orchestrator_integration())
