import asyncio
import json
import logging

from src.agent_orchestrator import AgentOrchestrator
from src.agents.neural_synthesis import get_synthesis_agent
from src.logging_config import get_logger

# Configure logging to show the "Magic" of Phase 33-35
logging.basicConfig(level=logging.INFO)
logger = get_logger("P35_Simulation")


async def run_p35_simulation():
    """
    Simulation of Phase 35: Recursive Meta-Synthesis.
    Demonstrates recursive refinement and template evolution.
    """
    logger.info("🚀 Starting Phase 35 Simulation: Recursive Meta-Synthesis")

    # 1. Setup Orchestrator & Register Synthesizer
    orchestrator = AgentOrchestrator()
    synthesizer = get_synthesis_agent()
    orchestrator.register_agent("neural_synthesizer", synthesizer)

    # --- MOCKING FOR DEMONSTRATION (PHASE 33-35) ---
    call_counts = {"resonance": 0, "execution": 0}

    async def mock_generate_async(system_prompt, user_prompt, **kwargs):
        # Mocking autonomous selection
        if "Agent Selector" in system_prompt:
            return {"content": '["landing_page_headline", "faq_builder", "newsletter_subject_line"]'}

        # Mocking synthesis (Phase 33/35)
        if "Neural Architect" in system_prompt or "Meta-Architect" in system_prompt:
            return {
                "content": """
            SYSTEM: You are the Vo3lk3r US-Fintech Expansion Strategist.
            Expertise: Regulatory Compliance (SEC), Financial Projections, Growth Marketing.
            CONTEXT: Using global data for SEC Fintech regulations.
            GOAL: Create a comprehensive entry strategy.
            """
            }

        # Mocking meta-optimization (Phase 35)
        if "Meta-Optimizer" in system_prompt:
            return {"content": "You are the specialized Vo3lk3r Fintech Architect for US Expansion."}

        # Mocking execution
        call_counts["execution"] += 1
        return {
            "content": json.dumps(
                {
                    "analysis": f"Expansion Analysis V{call_counts['execution']}: US market entry is complex but viable.",
                    "actions": ["SEC Registration", "Marketing V2"],
                    "confidence": 0.95,
                }
            )
        }

    # Inject mock
    synthesizer.llm.generate_async = mock_generate_async

    # Mock Resonance Evaluator (Phase 34/35)
    async def mock_evaluate(hybrid_prompt, task, output):
        from src.governance.resonance import ResonanceResult

        call_counts["resonance"] += 1

        if call_counts["resonance"] == 1:
            # First call returns low score to trigger recursion
            return ResonanceResult(
                coherence=0.6,
                domain_alignment=0.7,
                innovation=0.6,
                score=0.62,
                reason="Persona is a bit generic. Needs more fintech-specific depth.",
                feedback="Inject more SEC-specific terminology and focus on NY state regulations.",
            )
        else:
            # Second call returns high score
            return ResonanceResult(
                coherence=0.95,
                domain_alignment=0.9,
                innovation=0.85,
                score=0.92,
                reason="Excellent refinement. Deep domain expertise visible.",
                feedback="Perfect configuration for this task type.",
            )

    synthesizer.resonance_evaluator.evaluate = mock_evaluate
    # --------------------------------------------

    # 2. Define a complex, multi-domain task
    target_task = "Fintech Expansionsstrategie für US-Markt. SEC Compliance Fokus."

    # 3. Define the pool of available agents
    available_agents = ["faq_builder", "landing_page_headline", "newsletter_subject_line"]

    logger.info(f"Target Task: {target_task}")

    # 4. Execute Synthesis
    input_data = {
        "task": target_task,
        "available_agents": available_agents,
        "context_query": "US Fintech Expansion SEC Compliance",
    }

    logger.info("--- Initiating Recursive Meta-Synthesis ---")

    try:
        # Run the agent
        result = await synthesizer.run(input_data)

        if result.status == "success":
            logger.info("✅ Recursive Synthesis Successful!")

            output = result.output
            output.get("selected_agents", [])
            resonance = output.get("resonance", {})
            depth = output.get("recursive_depth", 0)
            final_result = output.get("result", {})

            print("\n" + "=" * 50)
            print("PHASE 35 SIMULATION RESULTS")
            print("=" * 50)
            print(f"Recursive Depth: {depth}")
            print(f"Final Resonance Score: {resonance.get('score'):.2f}")
            print(f"Feedback: {resonance.get('feedback')}")
            print("-" * 50)
            print("FINAL EXECUTION RESULT:")
            print(json.dumps(final_result, indent=2, ensure_ascii=False))
            print("=" * 50)

            # Check if template evolution happened (it should have because score > 0.6)
            if "fintech" in synthesizer.meta_engine.templates:
                logger.info("✨ Template Evolution Verified: 'fintech' template created.")
            else:
                logger.warning("⚠️ Template Evolution failed or was not triggered.")

        else:
            logger.error(f"❌ Synthesis Failed: {result.error}")

    except Exception as e:
        logger.exception(f"💥 Simulation crashed: {e}")


if __name__ == "__main__":
    asyncio.run(run_p35_simulation())
