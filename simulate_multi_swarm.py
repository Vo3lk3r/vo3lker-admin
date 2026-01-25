import asyncio
import json
import logging

from src.agents.neural_synthesis import get_multi_swarm_orchestrator

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def simulate_multi_swarm():
    print("🚀 Starting Phase 40: Multi-Swarm Orchestration Simulation...")

    orchestrator = get_multi_swarm_orchestrator()

    # Mock LLM calls inside the agent's dependencies
    # We'll mock the internal LLM clients of the orchestrator and its sub-agents

    # 1. Mock decomposition into domains
    async def mock_generate_async(system_prompt, user_prompt, json_mode=False, **kwargs):
        if "Multi-Swarm Architect" in system_prompt:
            return {
                "content": json.dumps(
                    [
                        {"domain": "Technical", "task": "Build the core banking infrastructure."},
                        {"domain": "Legal", "task": "Ensure compliance in 5 target countries."},
                    ]
                )
            }

        if "Swarm Governance Board" in system_prompt:
            return {
                "content": json.dumps(
                    {
                        "is_approved": True,
                        "risk_level": "low",
                        "findings": ["No high-risk role combinations found."],
                        "mitigations": [],
                    }
                )
            }

        if "Multi-Swarm Coordinator" in system_prompt:
            return {
                "content": json.dumps(
                    {
                        "global_strategy": "The Technical and Legal swarms are synchronized. Infra will be built to meet compliance specs.",
                        "domain_synergies": ["Legal requirements informed the database encryption level."],
                        "resolved_conflicts": ["Resolved data residency vs. latency trade-offs."],
                        "global_confidence": 0.95,
                    }
                )
            }

        # Fallback for sub-agents (MultiNeuralSynthesisAgent etc)
        if json_mode:
            return {"content": "{}"}
        return {"content": "Mocked response"}

    # Inject mock into orchestrator and its sub-agents
    orchestrator.llm.generate_async = mock_generate_async
    orchestrator.multi_agent.llm.generate_async = mock_generate_async
    orchestrator.governance.llm.generate_async = mock_generate_async
    orchestrator.comm_engine.llm.generate_async = mock_generate_async

    # Run simulation
    massive_goal = "Launch a global digital bank."
    input_data = {"goal": massive_goal, "available_agents": ["legal_nav", "finance_ctrl", "devops"]}

    print(f"Goal: {massive_goal}")
    result = await orchestrator.run(input_data)

    if result.status == "success":
        print("\n✅ Multi-Swarm Orchestration Successful!")
        print(f"Massive Goal: {result.output.get('massive_goal')}")
        print(f"Domains Identified: {len(result.output.get('domains', []))}")

        coord = result.output.get("global_coordination", {})
        print(f"Global Strategy: {coord.get('global_strategy')}")
        print(f"Confidence: {coord.get('global_confidence')}")

        gov = result.output.get("governance_audit", {})
        print(f"Governance Status: {'APPROVED' if gov.get('is_approved') else 'BLOCKED'}")
    else:
        print(f"\n❌ Multi-Swarm Orchestration Failed: {result.error}")


if __name__ == "__main__":
    asyncio.run(simulate_multi_swarm())
