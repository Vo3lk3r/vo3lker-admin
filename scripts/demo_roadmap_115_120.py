import asyncio
import os
import sys

# Add current directory to path so 'src' can be imported
sys.path.append(os.getcwd())

from unittest.mock import patch

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import AgentConfig
from src.agents.implementations import FinanceControllerAgent, GeneralistAgent
from src.shared_state import get_shared_state_manager


async def demo_phases_115_120():
    print("--- VO3LK3R ROADMAP DEMO: PHASES 115-120 ---")

    # Initialize Orchestrator
    orchestrator = AgentOrchestrator(max_workers=4)

    # 1. Setup Agents
    # ... (rest of setup)
    finance_agent = FinanceControllerAgent(
        AgentConfig(name="finance_critical", agent_type="finance", goal="Audit a high-value transaction of 5000 EUR.")
    )

    # Generalist for follow-up
    generalist_agent = GeneralistAgent(
        AgentConfig(name="generalist_report", agent_type="generalist", goal="Summarize the audit results for the CEO.")
    )

    orchestrator.register_agent("finance_critical", finance_agent)
    orchestrator.register_agent("generalist_report", generalist_agent, depends_on=["finance_critical"])

    print("\n[PHASE 115/116/117/120] Starting Workflow...")

    # Disable speculation for this demo to see synchronous roadmap logic flow
    os.environ["VO3LK3R_DISABLE_SPECULATION"] = "1"

    # Mock LLM for resonance analysis to test robust parsing (with comments!)
    mock_resonance_json = """
    ```json
    {
      "tone_score": 0.85, // Highly professional tone
      "alignment_score": 0.9, // Well aligned with audit goal
      "sentiment": "analytical",
      "reasoning": "The agent correctly identified the transaction amount and applied audit logic."
    }
    ```
    """

    with patch("src.llm_client.LLMClient.generate_async") as mock_gen:
        mock_gen.return_value = {"content": mock_resonance_json, "usage": {"total_tokens": 50}}

        # 2. Run Workflow
        initial_state = {
            "transaction_id": "TX-999-ROADMAP",
            "amount": 5000.0,
            "request": "Please audit this 5000 EUR payment for server upgrades.",
        }

        result = await orchestrator.run_workflow(
            workflow=["finance_critical", "generalist_report"], initial_state=initial_state
        )

    print("\n--- Workflow Finished ---")
    print(f"Success: {result.success}")

    # Wait a bit for background tasks (Doc synthesis, KG extraction)
    await asyncio.sleep(2)

    # 3. Inspect System State for Roadmap Features
    state_manager = get_shared_state_manager()

    print("\n[PHASE 115] Checkpoints created during run:")
    checkpoints = state_manager.get_checkpoints()
    if not checkpoints:
        print(" - No checkpoints found (Check if 'critical' in agent name or requires_approval=True)")
    for label, cp in checkpoints.items():
        print(f" - {label} (v{cp.version}) at {cp.timestamp}")

    print("\n[PHASE 116] Emotional Resonance Analysis:")
    finance_resonance = state_manager.get("finance_critical.resonance")
    if finance_resonance:
        print(
            f" - Finance Resonance: Tone={finance_resonance['tone_score']}, Alignment={finance_resonance['alignment_score']}, Sentiment='{finance_resonance['sentiment']}'"
        )
    else:
        print(" - No resonance data found for finance_critical")

    print("\n[PHASE 117] Resource Scaling Metrics (State DB):")
    # Accessing via _state since it's correctly initialized there
    scaler = orchestrator.resource_scaler
    db_metrics = scaler.metrics_history.get("state_db_InMemoryBackend", [])
    if db_metrics:
        last_m = db_metrics[-1]
        print(f" - Last DB Interaction: Latency={last_m.latency_avg:.2f}ms, Usage={last_m.usage_count}")
        needs = scaler.predict_scaling_needs("state_db_InMemoryBackend")
        if needs:
            print(f" - SCALING NEEDED: {needs['reason']} (Target Capacity: {needs['suggested_capacity']})")
        else:
            print(" - Scaling status: STABLE")

    # Cleanup
    await orchestrator.stop()
    print("\nDemo Complete.")


if __name__ == "__main__":
    # Ensure test mode is active for predictable LLM mocks if needed,
    # but we want to see the real logic flow.
    os.environ["VO3LK3R_TEST_MODE"] = "0"
    asyncio.run(demo_phases_115_120())
