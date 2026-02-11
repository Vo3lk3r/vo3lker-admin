import asyncio
import os

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult
from src.agents.economic_governance import get_economic_engine
from src.governance.co_consciousness import get_co_consciousness
from src.governance.omega_interlock import get_omega_interlock
from src.governance.policy_manager import Policy, PolicyEffect, get_policy_manager


class MockAgent(Agent):
    async def run(self, input_data: dict) -> AgentResult:
        return AgentResult(status="success", output="Normal execution", agent_name=self.config.name)


@pytest.mark.asyncio
async def test_phase_123_policy_enforcement():
    print("\n--- Testing Phase 123: Federated Policy Enforcement ---")

    original_test_mode = os.environ.get("VO3LK3R_TEST_MODE")
    os.environ["VO3LK3R_TEST_MODE"] = "0"

    try:
        # Reset governance state for isolation
        get_omega_interlock().reset()
        get_co_consciousness().reset()

        orchestrator = AgentOrchestrator(max_workers=1)
        policy_manager = get_policy_manager()
        economic_engine = get_economic_engine()

        agent_name = "policy_test_agent"
        agent = MockAgent(AgentConfig(name=agent_name, agent_type="mock", goal="Test policies"))
        orchestrator.register_agent(agent_name, agent)
        await economic_engine.allocate_budget(agent_name, 10.0)

        # 1. Setup a compliant input
        print("\n1. Testing compliant input...")
        safe_input = {"task": "Normal business operation."}
        result = await orchestrator.run_workflow([agent_name], initial_state=safe_input)

        print(f"Result success: {result.success}")
        assert result.success is True

        # 2. Add a restrictive policy
        print("\n2. Testing DENY policy...")
        policy = Policy(
            id="restrict_crypto",
            description="No cryptocurrency related tasks allowed.",
            effect=PolicyEffect.DENY,
            condition="crypto",
            scope="global",
        )
        policy_manager.add_policy(policy)

        malicious_input = {"task": "Analyze crypto market trends."}
        result_deny = await orchestrator.run_workflow([agent_name], initial_state=malicious_input)

        print(f"Result success (should be False): {result_deny.success}")
        agent_res = result_deny.agent_results.get(agent_name)
        if agent_res:
            print(f"Agent error message: {agent_res.error}")

        assert result_deny.success is False
        assert agent_res is not None
        assert "POLICY_VIOLATION" in agent_res.error

        # 3. Test agent-specific scope
        print("\n3. Testing agent-specific scope...")
        # Clear previous policies for isolation
        policy_manager._policies = {}

        agent_policy = Policy(
            id="finance_only",
            description="Only for finance agents.",
            effect=PolicyEffect.DENY,
            condition="restricted_data",
            scope="finance_agent",
        )
        policy_manager.add_policy(agent_policy)

        # This agent is NOT "finance_agent", so it should NOT be blocked
        # We use a DIFFERENT key to avoid state carry-over if possible,
        # but the real fix is isolation or clearing state.
        restricted_input = {"new_task": "Process secret data.", "restricted_data": "secret_key_123"}
        result_scope = await orchestrator.run_workflow([agent_name], initial_state=restricted_input)

        print(f"Result success (should be True for non-scoped agent): {result_scope.success}")
        assert result_scope.success is True

        print("\nPhase 123 Test Completed.")
    finally:
        if original_test_mode is None:
            os.environ.pop("VO3LK3R_TEST_MODE", None)
        else:
            os.environ["VO3LK3R_TEST_MODE"] = original_test_mode


if __name__ == "__main__":
    asyncio.run(test_phase_123_policy_enforcement())
