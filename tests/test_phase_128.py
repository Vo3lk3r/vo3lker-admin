import pytest

from src.governance.eval_mesh import get_eval_mesh
from src.governance.reputation import get_reputation_system
from src.governance.resource_arbitrage import get_arbitrage_engine


@pytest.mark.asyncio
async def test_phase_128_resource_arbitrage():
    print("\n--- Testing Phase 128: Predictive Resource Arbitrage ---")

    engine = get_arbitrage_engine()
    rep_sys = get_reputation_system()
    mesh = get_eval_mesh()

    # 1. Register agents
    engine.register_agent("donor_agent", 500.0)
    engine.register_agent("needy_agent", 5.0)

    # 2. Set reputation for priority
    rep_sys.update_stats(
        "needy_agent", success=True, latency=1.0, tokens={"prompt_tokens": 100, "completion_tokens": 50}
    )
    await mesh.submit_evaluation("needy_agent", "evaluator", 0.95, "Highly efficient agent.")

    # 3. Record usage to create demand prediction
    # Needy agent usage: [20, 25, 30] -> prediction will be > 30
    engine.record_usage("needy_agent", 20.0)
    engine.record_usage("needy_agent", 25.0)
    engine.record_usage("needy_agent", 30.0)

    # Donor agent usage: [10, 10, 10] -> prediction 10, budget 500 -> huge excess
    engine.record_usage("donor_agent", 10.0)
    engine.record_usage("donor_agent", 10.0)
    engine.record_usage("donor_agent", 10.0)

    print(
        f"Before Arbitrate - Donor: {engine.agent_budgets['donor_agent']}, Needy: {engine.agent_budgets['needy_agent']}"
    )

    # 4. Run arbitrage
    await engine.arbitrate()

    print(
        f"After Arbitrate - Donor: {engine.agent_budgets['donor_agent']}, Needy: {engine.agent_budgets['needy_agent']}"
    )

    # Needy agent should have received tokens from donor
    assert engine.agent_budgets["needy_agent"] > 5.0
    assert engine.agent_budgets["donor_agent"] < 500.0

    # 5. Test proactive request
    success = await engine.request_budget("needy_agent", 50.0)
    assert success is True
    assert engine.agent_budgets["needy_agent"] >= 50.0

    print("SUCCESS: Predictive Resource Arbitrage verified!")
