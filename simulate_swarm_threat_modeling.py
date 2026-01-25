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
    """Mocks LLM responses for Phase 44 simulation."""
    if "Multi-Swarm Architect" in system_prompt:
        return {
            "content": json.dumps(
                [
                    {"domain": "Financial", "task": "Design the core payment processing engine."},
                    {"domain": "Auth", "task": "Implement decentralized identity management."},
                ]
            )
        }

    if "Swarm Governance Engine" in system_prompt:
        return {"content": json.dumps({"is_approved": True, "risk_level": "low", "findings": ["Team is balanced."]})}

    if "Cross-Repo Sync Engine" in system_prompt:
        return {"content": json.dumps({"external_updates": [], "conflict_detected": False, "sync_score": 1.0})}

    if "Swarm Threat Modeling Engine" in system_prompt:
        return {
            "content": json.dumps(
                {
                    "vulnerabilities": ["Unencrypted PII in transit", "Insecure API endpoint /v1/debug"],
                    "predicted_threats": ["Insider threat", "SQL Injection"],
                    "risk_score": 0.85,
                    "mitigation_strategies": ["Enforce TLS 1.3", "Disable debug endpoints in production"],
                }
            )
        }

    if "NEURAL_SYNTHESIZER" in system_prompt or "NEURAL_SYNTHESIZER" in str(kwargs.get("agent_type", "")):
        return {
            "content": json.dumps(
                {
                    "selected_agents": ["SecurityAgent", "FinanceAgent"],
                    "result": "Architecture designed with basic security.",
                    "consensus": 0.88,
                }
            )
        }

    return {"content": "General mock response"}


async def simulate_threat_modeling():
    print("🚀 Starting Phase 44: Swarm-based Predictive Threat Modeling Simulation...")

    # Setup Orchestrator
    orchestrator = get_multi_swarm_orchestrator()

    # Mock the LLM client inside the orchestrator and its sub-engines
    orchestrator.llm.generate_async = AsyncMock(side_effect=mock_generate_async)
    orchestrator.governance.llm.generate_async = AsyncMock(side_effect=mock_generate_async)
    orchestrator.sync_engine.llm.generate_async = AsyncMock(side_effect=mock_generate_async)
    orchestrator.threat_engine.llm.generate_async = AsyncMock(side_effect=mock_generate_async)
    orchestrator.multi_agent.llm.generate_async = AsyncMock(side_effect=mock_generate_async)

    goal = "Develop a high-stakes crypto-asset management system."
    print(f"Goal: {goal}")

    # Run Orchestrator
    result = await orchestrator.run({"goal": goal})

    if result.status == "success":
        print("\n✅ Simulation Successful!")

        threats = result.output.get("threat_model", {})
        print(f"\n🛡️ Phase 44 Risk Score: {threats.get('risk_score', 0.0) * 100:.1f}%")
        print(f"Vulnerabilities Found: {len(threats.get('vulnerabilities', []))}")
        for v in threats.get("vulnerabilities", []):
            print(f"  - [VULN] {v}")

        print("\nMitigation Strategies:")
        for m in threats.get("mitigation_strategies", []):
            print(f"  - [FIX] {m}")

        # Verify memory persistence for high risk
        memory = get_memory_manager()
        mem_items = memory.search("CRITICAL THREAT PREDICTION", limit=1)
        if mem_items:
            print(f"\n💾 Persistence Verified: {mem_items[0].content}")
    else:
        print(f"\n❌ Simulation Failed: {result.error}")


if __name__ == "__main__":
    asyncio.run(simulate_threat_modeling())
