import asyncio
import os
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).parent.parent))

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult
from src.shared_state import get_shared_state_manager


class MockCriticalAgent(Agent):
    def __init__(self, config: AgentConfig, fail_verification=False):
        super().__init__(config)
        self.fail_verification = fail_verification

    async def run(self, input_data: dict) -> AgentResult:
        # Simulate some work that changes state
        state = get_shared_state_manager()
        await state.set("test_key", "changed_value", agent_name=self.config.name)

        return AgentResult(
            agent_name=self.config.name,
            status="success",
            output={"result": "sensitive_data_processed"},
            duration_seconds=0.1,
        )


async def validate_phase_115():
    print("=== Phase 115: Semantic State Rollback Validation ===")

    # Disable speculation for this test to ensure _execute_agent_logic is called
    os.environ["VO3LK3R_DISABLE_SPECULATION"] = "1"

    state = get_shared_state_manager()
    orchestrator = AgentOrchestrator()

    # 1. Setup initial state
    await state.set("test_key", "initial_value", agent_name="setup")
    print(f"Initial state: test_key = {state.get('test_key')}")

    # 3. Register a 'critical' agent
    # We name it 'finance_critical' to trigger the critical path logic in Orchestrator
    critical_agent = MockCriticalAgent(
        AgentConfig(name="finance_critical", goal="Process payments", agent_type="finance")
    )
    orchestrator.register_agent("finance_critical", critical_agent)

    # 3. Mock the VerificationAgent to return a HIGH RISK failure
    # This should trigger the rollback in Orchestrator
    from unittest.mock import AsyncMock

    orchestrator.verifier.verify_output = AsyncMock(
        return_value={
            "status": "failed",
            "risk_level": "high",
            "findings": ["CRITICAL: Potential double-spend detected in output simulation."],
        }
    )

    print("\nExecuting critical agent (expected to fail verification and rollback)...")

    # 4. Run the workflow
    # Note: Orchestrator._execute_agent_logic is what we want to test
    # but we can just run a simple workflow
    workflow = ["finance_critical"]
    result = await orchestrator.run_workflow(workflow, {"amount": 100})

    print(f"Workflow Status: {result.success}")
    if not result.success:
        print(f"Error: {result.error}")

    # 5. Verify Rollback
    final_value = state.get("test_key")
    print(f"Final state: test_key = {final_value}")

    if final_value == "initial_value":
        print("✅ SUCCESS: State was rolled back to initial value after verification failure.")
    else:
        print("❌ FAILURE: State was NOT rolled back!")


if __name__ == "__main__":
    asyncio.run(validate_phase_115())
