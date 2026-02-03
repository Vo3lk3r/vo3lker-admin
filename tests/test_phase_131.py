import asyncio
import os

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult
from src.agents.infra_replicator import get_infra_replicator


class SimpleAgent(Agent):
    async def run(self, input_data):
        await asyncio.sleep(0.1)
        return AgentResult(
            agent_name=self.config.name,
            status="success",
            output={"echo": input_data},
            duration_seconds=0.1,
            token_usage={"total_tokens": 10},
        )


@pytest.mark.asyncio
async def test_phase_131_auto_replication():
    """
    Test Phase 131: Self-Replicating Infrastructure.
    Verifies that the orchestrator triggers auto-replication when load is high.
    """
    from src.governance.co_consciousness import get_co_consciousness
    from src.governance.omega_interlock import get_omega_interlock

    # Reset safety metrics to avoid Interlock block
    co_con = get_co_consciousness()
    co_con.clear_memory()  # Reset drift

    interlock = get_omega_interlock()
    interlock.status = interlock.status.SAFE  # Force safe status for test

    # 1. Setup Orchestrator with small worker capacity to trigger load
    orchestrator = AgentOrchestrator(max_workers=1)

    replicator = get_infra_replicator()

    # Reset replicator state
    replicator.replications = []
    replicator.active_nodes = {"primary": {"status": "healthy", "load": 0.1, "type": "master"}}

    agent = SimpleAgent(AgentConfig(name="worker_1", goal="test", timeout=10, agent_type="worker"))
    orchestrator.register_agent("worker_1", agent)

    # PHASE 110 in register_agent might have increased max_workers.
    # Force it back to 1 for this test to trigger load-based replication.
    orchestrator.max_workers = 1
    orchestrator._semaphore = asyncio.Semaphore(1)

    # 2. Simulate high load by running a workflow while agents are active
    # We manually add an active agent to simulate high load
    orchestrator._active_agents.add("dummy_heavy_agent")

    # Now current_load = 1 / 1 = 1.0 (exceeds 0.85 threshold)

    # 3. Run a workflow which should trigger auto_scale_check
    # We must allow replication in test mode for this specific test
    os.environ["VO3LK3R_FORCE_GOVERNANCE"] = "1"
    try:
        result = await orchestrator.run_workflow(workflow=["worker_1"], initial_state={"task": "scale"})
    finally:
        os.environ.pop("VO3LK3R_FORCE_GOVERNANCE", None)

    assert result.success

    # 4. Verify replication was triggered
    report = replicator.get_health_report()
    assert report["node_count"] > 1
    assert any(r["status"] == "executed" for r in replicator.replications)
    assert any(r["type"] == "agent_node" for r in replicator.replications)

    print(f"\nPHASE 131 Verified: Replicated to {report['node_count']} nodes.")


if __name__ == "__main__":
    asyncio.run(test_phase_131_auto_replication())
