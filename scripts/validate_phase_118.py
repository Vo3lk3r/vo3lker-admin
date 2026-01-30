import asyncio
import logging
import os
import sys
from datetime import datetime

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.governance.emotional_resonance import ResonanceMetric, get_resonance_engine
from src.governance.eval_mesh import get_eval_mesh
from src.governance.persona_optimizer import get_persona_optimizer

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("ValidatePhase118")


async def validate_persona_evolution():
    print("\n--- Phase 118: Agent Persona Evolution Validation ---")
    optimizer = get_persona_optimizer()
    resonance_engine = get_resonance_engine()
    eval_mesh = get_eval_mesh()

    agent_name = "SupportAgent_Alpha"
    current_prompt = "You are a support agent. Answer questions concisely."
    goal = "Provide high-quality technical support to users."

    # 1. Scenario: Good Performance (Should skip optimization)
    print("\n[Step 1] Scenario: Good Performance...")
    # Seed good resonance
    for _ in range(5):
        resonance_engine.history.append(
            ResonanceMetric(
                agent_name=agent_name,
                timestamp=datetime.now().isoformat(),
                tone_score=0.95,
                alignment_score=0.98,
                sentiment="professional",
                metadata={"reasoning": "Excellent help."},
            )
        )
    # Seed good eval mesh score
    eval_mesh.submit_report(agent_name, 0.96, {"clarity": 0.97})

    new_prompt = await optimizer.optimize_persona(agent_name, current_prompt, goal)
    if new_prompt is None:
        print("✅ SUCCESS: Correctly skipped optimization for high-performing agent.")
    else:
        print("❌ FAILED: Unexpectedly optimized high-performing agent.")

    # 2. Scenario: Poor Resonance (Low Tone)
    print("\n[Step 2] Scenario: Poor Resonance (Low Tone)...")
    agent_b = "GrumpyBot"
    # Seed poor resonance
    for _ in range(12):  # More than 10 to trigger optimization
        resonance_engine.history.append(
            ResonanceMetric(
                agent_name=agent_b,
                timestamp=datetime.now().isoformat(),
                tone_score=0.3,
                alignment_score=0.5,
                sentiment="aggressive",
                metadata={"reasoning": "Agent was rude."},
            )
        )

    new_prompt = await optimizer.optimize_persona(agent_b, "You are a bot.", "Be helpful.")
    if new_prompt and new_prompt != "You are a bot.":
        print("✅ SUCCESS: Generated new persona for low-tone agent.")
        print(f"Evolution Reason: {optimizer.evolution_history[agent_b][-1]['metrics']}")
    else:
        print("❌ FAILED: Did not optimize for low resonance.")

    # 3. Scenario: Target Style Change
    print("\n[Step 3] Scenario: Target Style (Creative)...")
    agent_c = "CreativeWriter"
    # Seed mediocre performance to trigger optimization
    for _ in range(12):
        resonance_engine.history.append(
            ResonanceMetric(
                agent_name=agent_c,
                timestamp=datetime.now().isoformat(),
                tone_score=0.6,
                alignment_score=0.6,
                sentiment="neutral",
                metadata={"reasoning": "Standard output."},
            )
        )

    new_prompt = await optimizer.optimize_persona(
        agent_c, "Write text.", "Write stories.", target_style="whimsical and poetic"
    )
    if new_prompt:
        print("✅ SUCCESS: Generated new persona with target style 'whimsical and poetic'.")
        # In a real run we'd check if the prompt contains whimsical elements,
        # but here we check if it was recorded.
        entry = optimizer.evolution_history[agent_c][-1]
        print(f"Recorded Style: {entry['style']}")
    else:
        print("❌ FAILED: Did not optimize for target style.")

    print("\n--- Validation Complete ---")


if __name__ == "__main__":
    asyncio.run(validate_persona_evolution())
