import asyncio
import json

# Add project root to path
import sys
from pathlib import Path
from unittest.mock import AsyncMock

sys.path.append(str(Path(__file__).parent))

from src.agents.neural_synthesis import get_multi_swarm_orchestrator
from src.memory.manager import get_memory_manager


async def mock_generate_async(system_prompt, user_prompt, json_mode=False, **kwargs):
    """Mocks LLM responses for Phase 43 simulation."""
    if "Multi-Swarm Architect" in system_prompt:
        return {
            "content": json.dumps(
                [
                    {"domain": "Technical", "task": "Design a scalable API architecture."},
                    {"domain": "Compliance", "task": "Ensure GDPR and data privacy alignment."},
                ]
            )
        }

    if "Swarm Governance Engine" in system_prompt:
        return {
            "content": json.dumps(
                {
                    "is_approved": True,
                    "risk_level": "low",
                    "findings": ["Team composition is balanced.", "Domains are well-defined."],
                }
            )
        }

    if "Cross-Repo Sync Engine" in system_prompt:
        return {
            "content": json.dumps(
                {
                    "external_updates": [
                        "External repo 'finance-system' already has a vetted GDPR module.",
                        "Consensus in 'global-auth' repo suggests using OAuth2.1 over 2.0.",
                    ],
                    "conflict_detected": False,
                    "sync_score": 0.92,
                }
            )
        }

    if "NEURAL_SYNTHESIZER" in system_prompt or "NEURAL_SYNTHESIZER" in str(kwargs.get("agent_type", "")):
        return {
            "content": json.dumps(
                {
                    "selected_agents": ["DevOpsAgent", "SecurityAgent"],
                    "result": "Domain task completed successfully.",
                    "consensus": 0.85,
                }
            )
        }

    return {"content": "General mock response"}


async def simulate_cross_repo_sync():
    print("🚀 Starting Phase 43: Cross-Repo Swarm Synchronization Simulation...")

    # Setup Orchestrator
    orchestrator = get_multi_swarm_orchestrator()

    # Mock the LLM client inside the orchestrator and its sub-engines
    orchestrator.llm.generate_async = AsyncMock(side_effect=mock_generate_async)
    orchestrator.governance.llm.generate_async = AsyncMock(side_effect=mock_generate_async)
    orchestrator.sync_engine.llm.generate_async = AsyncMock(side_effect=mock_generate_async)
    orchestrator.multi_agent.llm.generate_async = AsyncMock(side_effect=mock_generate_async)

    # Pre-seed memory with a "fake" federated entry to trigger the sync engine
    memory = get_memory_manager()
    memory.add(
        content="Existing swarm in repo 'finance-system' is working on GDPR modules.",
        metadata={"type": "swarm_state", "repo": "finance-system", "goal": "Global Compliance"},
    )

    goal = "Build a GDPR-compliant Global Payment System."
    print(f"Goal: {goal}")

    # Run Orchestrator
    result = await orchestrator.run({"goal": goal})

    if result.status == "success":
        print("\n✅ Simulation Successful!")
        print(f"Domains: {[d['domain'] for d in result.output['domains']]}")

        sync = result.output.get("sync_results", {})
        print(f"\n🔄 Phase 43 Sync Score: {sync.get('sync_score', 0.0) * 100:.1f}%")
        print(f"Conflict Detected: {sync.get('conflict_detected')}")
        print("External Updates:")
        for up in sync.get("external_updates", []):
            print(f"  - {up}")

        # Verify memory persistence
        mem_items = memory.search("Cross-Repo Sync", limit=1)
        if mem_items:
            print(f"\n💾 Persistence Verified: {mem_items[0].content}")
    else:
        print(f"\n❌ Simulation Failed: {result.error}")


if __name__ == "__main__":
    asyncio.run(simulate_cross_repo_sync())
