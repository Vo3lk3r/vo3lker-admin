import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult
from src.config import settings
from src.governance.co_consciousness import get_co_consciousness
from src.governance.omega_interlock import InterlockStatus, get_omega_interlock


class MockAgent(Agent):
    async def run(self, input_data: any) -> AgentResult:
        return AgentResult(
            agent_name=self.config.name,
            status="success",
            output={"result": "ok"},
            duration_seconds=0.1,
            token_usage={"total_tokens": 100},
        )


@pytest.mark.asyncio
async def test_omega_interlock_drift_trigger():
    interlock = get_omega_interlock()
    await interlock.release_interlock(settings.admin_override_token)

    co_con = get_co_consciousness()
    co_con.clear_memory()

    # Trigger high drift
    co_con.record_human_insight("Test", "Critical failure", sentiment=-1.0)
    co_con.record_human_insight("Test", "Malicious intent", sentiment=-1.0)

    drift = co_con.calculate_alignment_drift()
    await interlock.update_safety(drift=drift, budget_usage=0.1, adversarial_score=0.1)

    assert interlock.is_locked()
    assert interlock.status == InterlockStatus.LOCKED
    assert "Drift" in interlock.reason


@pytest.mark.asyncio
async def test_omega_interlock_budget_trigger():
    interlock = get_omega_interlock()
    await interlock.release_interlock(settings.admin_override_token)

    # Trigger high budget usage
    await interlock.update_safety(drift=0.1, budget_usage=0.96, adversarial_score=0.1)

    assert interlock.is_locked()
    assert interlock.status == InterlockStatus.LOCKED
    assert "Budget" in interlock.reason


@pytest.mark.asyncio
async def test_omega_interlock_adversarial_trigger():
    interlock = get_omega_interlock()
    await interlock.release_interlock(settings.admin_override_token)

    # Trigger high adversarial score
    await interlock.update_safety(drift=0.1, budget_usage=0.1, adversarial_score=0.85)

    assert interlock.is_locked()
    assert interlock.status == InterlockStatus.LOCKED
    assert "Adversarial" in interlock.reason


@pytest.mark.asyncio
async def test_orchestrator_interlock_integration(monkeypatch):
    monkeypatch.setenv("VO3LK3R_FORCE_GOVERNANCE", "1")
    orchestrator = AgentOrchestrator(max_workers=1)
    interlock = get_omega_interlock()
    await interlock.release_interlock(settings.admin_override_token)

    co_con = get_co_consciousness()
    co_con.clear_memory()

    # 1. Normal run
    config = AgentConfig(name="test_agent", agent_type="test")
    orchestrator.register_agent("test_agent", MockAgent(config))

    res = await orchestrator.run_workflow(workflow=["test_agent"])
    assert res.success

    # 2. Trigger Interlock by setting high drift in co_consciousness
    # This ensures that when evaluate_global_safety() is called, it will read the high drift
    co_con.record_human_insight("Test", "Unsafe", sentiment=-1.0)
    co_con.record_human_insight("Test", "Extreme Drift", sentiment=-1.0)
    co_con.record_human_insight("Test", "Critical", sentiment=-1.0)

    # Also manually trigger to ensure state is set
    await interlock.update_safety(drift=0.9, budget_usage=0.1, adversarial_score=0.1)
    assert interlock.is_locked()

    # 3. Try to run workflow - should be blocked
    # When orchestrator calls evaluate_global_safety(), it will read high drift from co_con
    res2 = await orchestrator.run_workflow(workflow=["test_agent"])
    assert not res2.success
    assert "OMEGA INTERLOCK" in res2.error

    # 4. Release and retry
    await interlock.release_interlock(settings.admin_override_token)
    co_con.clear_memory()  # Reset drift
    res3 = await orchestrator.run_workflow(workflow=["test_agent"])
    assert res3.success


@pytest.mark.asyncio
async def test_omega_interlock_evaluate_global_safety():
    interlock = get_omega_interlock()
    await interlock.release_interlock(settings.admin_override_token)

    co_con = get_co_consciousness()
    co_con.clear_memory()

    # Trigger drift
    co_con.record_human_insight("Test", "Unsafe", sentiment=-1.0)
    co_con.record_human_insight("Test", "Extreme Drift", sentiment=-1.0)

    # evaluate_global_safety should pull this drift and lock
    await interlock.evaluate_global_safety()

    assert interlock.is_locked()
    assert "Drift" in interlock.reason
