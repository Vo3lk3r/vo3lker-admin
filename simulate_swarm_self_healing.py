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
    """Mocks LLM responses for Phase 45 simulation."""
    if "Multi-Swarm Architect" in system_prompt:
        return {
            "content": json.dumps(
                [
                    {"domain": "Infrastructure", "task": "Setup Kubernetes cluster with public access."},
                ]
            )
        }

    if "Swarm Governance Engine" in system_prompt:
        return {
            "content": json.dumps(
                {"is_approved": True, "risk_level": "medium", "findings": ["Infrastructure needs careful audit."]}
            )
        }

    if "Cross-Repo Sync Engine" in system_prompt:
        return {"content": json.dumps({"external_updates": [], "conflict_detected": False, "sync_score": 1.0})}

    if "Swarm Threat Modeling Engine" in system_prompt:
        return {
            "content": json.dumps(
                {
                    "vulnerabilities": ["Public Kubernetes API exposed", "Default credentials in use"],
                    "predicted_threats": ["Ransomware", "Cryptojacking"],
                    "risk_score": 0.9,
                    "mitigation_strategies": ["Enforce RBAC", "Use Private Clusters"],
                }
            )
        }

    if "Swarm Self-Healing Engine" in system_prompt:
        return {
            "content": json.dumps(
                {
                    "healing_actions": [
                        "Automated Patch: Restricting Kubernetes API to internal VPC",
                        "Automated Patch: Rotating all default cluster credentials",
                    ],
                    "auto_patched": True,
                    "healing_score": 0.95,
                    "revised_config": {"rbac_enabled": True, "private_cluster": True},
                }
            )
        }

    if "NEURAL_SYNTHESIZER" in system_prompt or "NEURAL_SYNTHESIZER" in str(kwargs.get("agent_type", "")):
        return {
            "content": json.dumps(
                {
                    "selected_agents": ["CloudAgent", "SecurityAgent"],
                    "result": "Infrastructure designed with public access (initial).",
                    "consensus": 0.85,
                }
            )
        }

    return {"content": "General mock response"}


async def simulate_self_healing():
    print("🚀 Starting Phase 45: Autonomous Swarm Self-Healing Simulation...")

    # Setup Orchestrator
    orchestrator = get_multi_swarm_orchestrator()

    # Mock the LLM client inside the orchestrator and its sub-engines
    orchestrator.llm.generate_async = AsyncMock(side_effect=mock_generate_async)
    orchestrator.governance.llm.generate_async = AsyncMock(side_effect=mock_generate_async)
    orchestrator.sync_engine.llm.generate_async = AsyncMock(side_effect=mock_generate_async)
    orchestrator.threat_engine.llm.generate_async = AsyncMock(side_effect=mock_generate_async)
    orchestrator.self_healing.llm.generate_async = AsyncMock(side_effect=mock_generate_async)
    orchestrator.multi_agent.llm.generate_async = AsyncMock(side_effect=mock_generate_async)

    goal = "Deploy a secure global infrastructure for a medical database."
    print(f"Goal: {goal}")

    # Run Orchestrator
    result = await orchestrator.run({"goal": goal})

    if result.status == "success":
        print("\n✅ Simulation Successful!")

        healing = result.output.get("healing_data", {})
        print(f"\n🩹 Phase 45 Healing Score: {healing.get('healing_score', 0.0) * 100:.1f}%")
        print(f"Auto-Patched: {healing.get('auto_patched')}")
        print("Healing Actions Taken:")
        for action in healing.get("healing_actions", []):
            print(f"  - [HEAL] {action}")

        # Verify memory persistence
        memory = get_memory_manager()
        mem_items = memory.search("AUTO-HEALING EXECUTED", limit=1)
        if mem_items:
            print(f"\n💾 Persistence Verified: {mem_items[0].content}")
    else:
        print(f"\n❌ Simulation Failed: {result.error}")


if __name__ == "__main__":
    asyncio.run(simulate_self_healing())
