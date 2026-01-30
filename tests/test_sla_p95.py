import asyncio

import pytest

from src.agents.sla_governance import AgreementStatus, get_sla_engine
from src.shared_state import get_shared_state_manager


@pytest.mark.asyncio
async def test_sla_p95_latency_tracking():
    sla = get_sla_engine()
    state = get_shared_state_manager()

    provider = "p_swarm_p95"
    consumer = "c_swarm_p95"

    # 1. Create Agreement with P95 metric
    agreement_id = await sla.create_agreement(
        provider_swarm=provider,
        consumer_swarm=consumer,
        service_type="capability",
        service_id="test_p95",
        price=50.0,
        metrics={"latency_p95_max": 0.5},
    )

    # 2. Report several good performances
    # We need at least some data points
    for _ in range(10):
        await sla.report_performance(agreement_id, {"latency": 0.2})

    status_data = state.get(f"sla:agreement:{agreement_id}")
    assert status_data["status"] == AgreementStatus.ACTIVE.value
    assert len(status_data["performance_history"]) == 10

    # 3. Report a breach via P95
    # Even if one request is fast, if enough are slow, P95 will exceed
    for _ in range(10):
        await sla.report_performance(agreement_id, {"latency": 0.8})

    status_data = state.get(f"sla:agreement:{agreement_id}")
    # P95 of [0.2*10, 0.8*10] (20 points)
    # 20 * 0.95 = 19th element. 19th element is 0.8.
    # 0.8 > 0.5 target -> Breach.
    assert status_data["status"] == AgreementStatus.BREACHED.value
    print("✅ P95 Latency Breach detected correctly.")


if __name__ == "__main__":
    asyncio.run(test_sla_p95_latency_tracking())
