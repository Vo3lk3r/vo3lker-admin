import asyncio
import sys
from pathlib import Path

import pytest

# Add project root to sys.path
repo_root = Path(__file__).parent.parent
sys.path.append(str(repo_root))

from src.agent_orchestrator import AgentOrchestrator  # noqa: E402
from src.governance.emotional_resonance import ResonanceMetric, get_resonance_engine  # noqa: E402


@pytest.mark.asyncio
async def test_phase_118():
    print("--- Testing Phase 118: Agent Persona Evolution & Style Optimization ---")

    orchestrator = AgentOrchestrator()
    resonance_engine = get_resonance_engine()

    # 1. Seed some poor resonance metrics for an agent
    print("Seeding poor resonance metrics for 'MoodyAgent'...")
    for _ in range(5):
        resonance_engine.history.append(
            ResonanceMetric(
                agent_name="MoodyAgent",
                timestamp="2026-01-28T00:00:00",
                tone_score=0.2,
                alignment_score=0.4,
                sentiment="aggressive",
                metadata={"reasoning": "Agent was rude and off-topic."},
            )
        )

    # 2. Register the agent
    from src.agents.base import AgentConfig
    from tests.test_phase_116 import MoodAgent

    orchestrator.register_agent(
        "MoodyAgent",
        MoodAgent(
            AgentConfig(name="MoodyAgent", agent_type="helper", goal="Be a helpful assistant."), "WHAT DO YOU WANT???"
        ),
    )

    # 3. Trigger persona optimization
    print("\nTriggering persona optimization...")
    success = await orchestrator.optimize_agent_persona("MoodyAgent")

    if success:
        print("\nSUCCESS: PersonaOptimizer generated a new prompt for MoodyAgent.")
        history = orchestrator.persona_optimizer.evolution_history.get("MoodyAgent")
        if history:
            print(f"New Prompt Suggested: {history[-1]['new_prompt'][:100]}...")
    else:
        print("\nFAILED: Persona optimization was not successful.")


if __name__ == "__main__":
    asyncio.run(test_phase_118())
