import asyncio

import structlog

from src.agents.economic_governance import get_economic_engine
from src.agents.sla_governance import AgreementStatus, get_sla_engine
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


async def verify_phase_95():
    print("🚀 Starting Phase 95 Verification: SLA & Dispute Governance")

    sla = get_sla_engine()
    economic = get_economic_engine()
    state = get_shared_state_manager()

    provider = "swarm_provider_95"
    consumer = "swarm_consumer_95"

    # 1. Create Agreement
    print("\n--- 1. Creating Service Agreement ---")
    agreement_id = await sla.create_agreement(
        provider_swarm=provider,
        consumer_swarm=consumer,
        service_type="capability",
        service_id="test_service_123",
        price=100.0,
        metrics={"latency_max": 1.0, "success_rate_min": 0.95},
    )
    print(f"✅ Agreement created: {agreement_id}")

    # 2. Report Good Performance
    print("\n--- 2. Reporting Good Performance ---")
    await sla.report_performance(agreement_id, {"latency_max": 0.5, "success_rate_min": 0.98})

    status_data = state.get(f"sla:agreement:{agreement_id}")
    assert status_data["status"] == AgreementStatus.ACTIVE.value
    print("✅ Agreement remains ACTIVE after good performance.")

    # 3. Report Breach (High Latency)
    print("\n--- 3. Reporting SLA Breach (High Latency) ---")
    # Setup provider budget to see slash
    economic.budgets[provider] = type(
        "obj", (object,), {"swarm_id": provider, "total_budget": 1000.0, "spent": 0.0, "last_transaction": None}
    )

    await sla.report_performance(agreement_id, {"latency_max": 2.5})  # Target was 1.0

    status_data = state.get(f"sla:agreement:{agreement_id}")
    assert status_data["status"] == AgreementStatus.BREACHED.value
    print("✅ Agreement marked as BREACHED.")

    # 4. Verify Economic Slasher
    print("\n--- 4. Verifying Economic Penalty ---")
    # Penalty is 50% of price (100.0) = 50.0
    # In my record_transaction it adds to 'spent'
    assert economic.budgets[provider].spent == 50.0
    print(f"✅ Provider {provider} slashed by 50.0. Spent: {economic.budgets[provider].spent}")

    print("\n✨ PHASE 95 VALIDATED: SLA Governance & Dispute Engine is fully operational.")


if __name__ == "__main__":
    asyncio.run(verify_phase_95())
