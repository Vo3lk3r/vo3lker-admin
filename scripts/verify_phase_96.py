import asyncio
import os
import sys

# Set PYTHONPATH to root
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.agents.economic_governance import get_economic_engine
from src.agents.neural_evolution import get_neural_engine
from src.agents.sla_governance import get_sla_engine
from src.memory.manager import get_memory_manager
from src.shared_state import get_shared_state_manager


async def verify_phase_96():
    print("=== Phase 96: Neural Synthesis & Evolutionary Architecture Verification ===")

    sla = get_sla_engine()
    neural = get_neural_engine()
    get_economic_engine()
    get_shared_state_manager()
    memory = get_memory_manager()

    provider = "optimizer_swarm"
    consumer = "requester_swarm"

    # 1. Create a simulated SLA breach to trigger evolution
    print("\n--- 1. Creating Simulated SLA Breach ---")
    agreement_id = await sla.create_agreement(
        provider_swarm=provider,
        consumer_swarm=consumer,
        service_type="capability",
        service_id="test_neural_96",
        price=200.0,
        metrics={"latency_max": 1.0},
    )

    # Report breach
    await sla.report_performance(agreement_id, {"latency_max": 3.5})
    print(f"Breach reported for {agreement_id}")
    await asyncio.sleep(2)  # Give ChromaDB time to index

    # 2. Trigger Neural Analysis
    print("\n--- 2. Triggering Neural Evolution Analysis ---")
    await neural.analyze_and_evolve()

    neural_state = await neural.get_state()
    print(f"Current Generation: {neural_state.generation}")
    print(f"Active Proposals: {len(neural_state.active_proposals)}")

    assert len(neural_state.active_proposals) > 0, "No neural proposals generated after breach!"

    proposal = neural_state.active_proposals[-1]
    print(f"Latest Proposal: {proposal.id} for {proposal.target_swarm}")
    print(f"Proposed Change: {proposal.proposed_change}")

    # 3. Apply the proposal
    print("\n--- 3. Applying Neural Optimization ---")
    success = await neural.apply_proposal(proposal.id)
    assert success is True, "Failed to apply neural proposal!"

    # Verify status in memory (use empty query to avoid EF crashes)
    await asyncio.sleep(3)  # Give ChromaDB time to index
    memory_results = memory.search("", limit=50)
    found_log = any(proposal.id in item.content and "APPLIED" in item.content for item in memory_results)
    if not found_log:
        print("DEBUG: Memory content not found. Recent items:")
        for item in memory_results[:5]:
            print(f" - {item.content}")

    assert found_log is True, "Optimization application not logged to memory!"
    print("Optimization applied and logged successfully.")

    # 4. Final State Check
    final_state = await neural.get_state()
    assert any(p.id == proposal.id and p.status == "applied" for p in final_state.active_proposals)
    print(
        f"Final Architecture State: Generation {final_state.generation}, Score: {final_state.global_intelligence_score}"
    )

    print("\n✅ Phase 96 Verification Successful!")


if __name__ == "__main__":
    asyncio.run(verify_phase_96())
