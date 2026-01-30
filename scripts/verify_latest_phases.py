import asyncio
import os
import sys
from datetime import datetime

# Ensure project root is in path
sys.path.append(os.getcwd())

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig
from src.governance.co_consciousness import get_co_consciousness
from src.governance.eval_mesh import get_eval_mesh
from src.governance.omega_interlock import get_omega_interlock
from src.governance.resource_arbitrage import get_arbitrage_engine


class MockAgent(Agent):
    async def _execute(self, input_data: any) -> dict:
        # Phase 128: Mock token usage in LLM context
        from src.llm_client import token_usage_var

        usage = token_usage_var.get()
        if usage is not None:
            usage["prompt_tokens"] = 50
            usage["completion_tokens"] = 100
            usage["total_tokens"] = 150
        else:
            token_usage_var.set({"prompt_tokens": 50, "completion_tokens": 100, "total_tokens": 150})
        return {"result": "ok"}


async def verify_phases_126_130():
    print(f"\n{'=' * 60}")
    print("VERIFYING PHASES 126-130: Advanced Governance & Orchestration")
    print(f"Started at: {datetime.now().isoformat()}")
    print(f"{'=' * 60}\n")

    os.environ["VO3LK3R_TEST_MODE"] = "1"
    os.environ["VO3LK3R_DISABLE_SPECULATION"] = "1"

    orchestrator = AgentOrchestrator(max_workers=1)

    # 0. Ensure Interlock is SAFE at start and memory is clean
    interlock = get_omega_interlock()
    await interlock.release_interlock("VO3LK3R_ADMIN_OVERRIDE")
    co_con = get_co_consciousness()
    co_con.clear_memory()

    # 1. Register Agent (Triggers Phase 128 registration)
    agent_name = "integration_test_agent"
    config = AgentConfig(name=agent_name, agent_type="test", goal="Verify integration")

    # PHASE 120: Allocate budget for the test agent to pass pre-verification
    from src.agents.economic_governance import get_economic_engine

    econ_engine = get_economic_engine()
    await econ_engine.allocate_budget(agent_name, 10.0)
    await econ_engine.allocate_budget("TestSwarm", 10.0)  # For swarms

    orchestrator.register_agent(agent_name, MockAgent(config), use_smart_retry=True)

    arb_engine = get_arbitrage_engine()
    if agent_name in arb_engine.agent_budgets:
        print("✅ Phase 128: Agent auto-registered in Arbitrage Engine")
    else:
        print("❌ Phase 128: Agent NOT registered in Arbitrage Engine")

    # 2. Run Workflow (Triggers Phase 128 Arbitrate, Phase 127 Eval, Phase 130 Check)
    print("\nRunning workflow...")
    await orchestrator.run_workflow(workflow=[agent_name], initial_state={"start": True})

    # Check Eval Mesh (Phase 127)
    await asyncio.sleep(1.0)  # Wait for background tasks
    mesh = get_eval_mesh()
    rep = mesh.get_agent_reputation(agent_name)
    if rep and rep["count"] >= 1:
        print(f"✅ Phase 127: Evaluation recorded for {agent_name} (Score: {rep['avg_score']})")
    else:
        print("❌ Phase 127: Evaluation NOT recorded")

    # Check Arbitrage usage (Phase 128)
    usage = arb_engine.usage_history.get(agent_name, [])
    if len(usage) >= 1 and usage[-1] == 150.0:
        print(f"✅ Phase 128: Token usage (150) recorded for {agent_name}")
    else:
        print("❌ Phase 128: Token usage NOT recorded")

    # 3. Test Omega Interlock (Phase 130)
    interlock = get_omega_interlock()
    co_con = get_co_consciousness()

    print("\nTriggering Interlock...")
    co_con.record_human_insight("Critical", "Malicious intent detected.", sentiment=-1.0)
    co_con.record_human_insight("Critical", "Extreme safety violation.", sentiment=-1.0)

    # Use the new integrated evaluation
    await interlock.evaluate_global_safety()

    if interlock.is_locked():
        print(f"✅ Phase 130: Omega Interlock ACTIVATED (Status: {interlock.status.value})")

        # Try running another workflow - should be blocked
        res = await orchestrator.run_workflow(workflow=[agent_name])
        if not res.success and "OMEGA INTERLOCK ACTIVE" in res.error:
            print("✅ Phase 130: Workflow correctly blocked by Interlock")
        else:
            print("❌ Phase 130: Workflow was NOT blocked by Interlock!")
    else:
        print("❌ Phase 130: Omega Interlock failed to activate")

    # 4. Release Interlock
    interlock.release_interlock("VO3LK3R_ADMIN_OVERRIDE")
    if not interlock.is_locked():
        print("✅ Phase 130: Interlock released via Admin Override")

    print(f"\n{'=' * 60}")
    print("VERIFICATION COMPLETE")
    print(f"{'=' * 60}\n")


if __name__ == "__main__":
    asyncio.run(verify_phases_126_130())
