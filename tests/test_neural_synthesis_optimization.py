import asyncio
import json
import os

from src.agents.neural_synthesis import get_multi_swarm_orchestrator


async def main():
    print("\n=== STARTING NEURAL SYNTHESIS PROMPT OPTIMIZATION TEST ===\n")

    # 1. Setup training directory
    training_dir = os.path.join("docs", "training")
    processed_dir = os.path.join(training_dir, "processed")
    os.makedirs(training_dir, exist_ok=True)

    # 2. Create a dummy trace for a known agent (e.g. LegalNavigatorAgent)
    # We use the agent_id from prompts.json or the name
    trace_id = "test_trace_optimization_001"
    trace_file = os.path.join(training_dir, f"{trace_id}.json")

    dummy_trace = {
        "trace_id": trace_id,
        "agent_name": "LegalNavigatorAgent",
        "steps": [
            {"step_type": "reasoning", "content": "Analyzing contract..."},
            {
                "step_type": "error",
                "content": "The agent failed to identify the specific clause regarding liability limits in EU law.",
            },
            {"step_type": "reasoning", "content": "Retrying with broader search..."},
        ],
    }

    with open(trace_file, "w", encoding="utf-8") as f:
        json.dump(dummy_trace, f, indent=2)

    print(f"Created dummy trace for LegalNavigatorAgent at {trace_file}")

    # 3. Initialize Orchestrator
    orchestrator = get_multi_swarm_orchestrator()

    # Mock LLM response for optimization to avoid actual API calls in test
    # (Optional: If LLM is configured, it will run for real)

    print("Triggering optimization process...")
    result = await orchestrator.optimize_agents_from_traces()

    print("\nOptimization Result:")
    print(json.dumps(result, indent=2))

    # 4. Verify results
    if result.get("status") == "success":
        print("\n✅ Optimization process executed successfully.")

        # Check if file was moved
        if os.path.exists(os.path.join(processed_dir, f"{trace_id}.json")):
            print(f"✅ Trace file was correctly moved to {processed_dir}")
        else:
            print("❌ Trace file was NOT moved.")
    else:
        print(f"\n❌ Optimization process failed or skipped: {result.get('reason')}")

    print("\n=== TEST COMPLETED ===")


if __name__ == "__main__":
    asyncio.run(main())
