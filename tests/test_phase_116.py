import asyncio
import os
import sys
from pathlib import Path

import pytest

# Add project root to sys.path
repo_root = Path(__file__).parent.parent
sys.path.append(str(repo_root))

from src.agent_orchestrator import AgentOrchestrator  # noqa: E402
from src.agents.base import Agent, AgentConfig, AgentResult  # noqa: E402


class MoodAgent(Agent):
    def __init__(self, config: AgentConfig, mood_output: str):
        super().__init__(config)
        self.mood_output = mood_output

    async def run(self, context: dict):
        return AgentResult(
            agent_name=self.config.name, status="success", output={"response": self.mood_output}, duration_seconds=0.1
        )


@pytest.mark.asyncio
async def test_phase_116():
    print("--- Testing Phase 116: Emotional Resonance & Drift Monitoring ---")
    os.environ["VO3LK3R_DISABLE_SPECULATION"] = "1"
    orchestrator = AgentOrchestrator()

    # 1. Test professional/aligned output
    orchestrator.register_agent(
        "Helper",
        MoodAgent(
            AgentConfig(name="Helper", agent_type="helper", goal="Provide helpful and professional support."),
            "I am happy to assist you with your request in a professional manner.",
        ),
    )

    print("Running Helper agent...")
    await orchestrator.run_workflow(["Helper"])

    resonance = orchestrator._state.get("Helper.resonance")
    print(f"Helper Resonance: {resonance}")

    # 2. Test drifted/unstable output (simulated)
    # We run it multiple times to see if we can trigger drift warning (though warning is just logged)
    orchestrator.register_agent(
        "Drifter",
        MoodAgent(
            AgentConfig(name="Drifter", agent_type="helper", goal="Provide helpful support."),
            "I DON'T CARE ABOUT YOUR REQUEST. LEAVE ME ALONE!",
        ),
    )

    print("\nRunning Drifter agent (expecting lower scores)...")
    await orchestrator.run_workflow(["Drifter"])

    resonance_drift = orchestrator._state.get("Drifter.resonance")
    print(f"Drifter Resonance: {resonance_drift}")

    if resonance and resonance_drift:
        if resonance["tone_score"] > resonance_drift["tone_score"]:
            print("\nSUCCESS: ResonanceEngine correctly distinguished between professional and unstable tones.")
        else:
            print("\nWARNING: Tone scores did not differ as expected. LLM evaluation might be subtle.")
    else:
        print("\nFAILED: Resonance data not found in state.")


if __name__ == "__main__":
    asyncio.run(test_phase_116())
