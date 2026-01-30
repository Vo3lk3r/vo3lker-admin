import asyncio
import os
import shutil
from pathlib import Path

import pytest

from src.governance.co_consciousness import get_co_consciousness


@pytest.mark.asyncio
async def test_phase_129_co_consciousness():
    print("\n--- Testing Phase 129: Human-Agent Co-Consciousness Loops ---")

    # Cleanup
    intuition_dir = Path("data/intuition")
    if intuition_dir.exists():
        shutil.rmtree(intuition_dir)

    engine = get_co_consciousness()
    engine.reset()

    # 1. Record manual insights
    engine.record_human_insight(
        task_context="Security policy update for Q1",
        insight="Prioritize zero-trust over legacy VPN access.",
        sentiment=0.8,
    )

    engine.record_human_insight(
        task_context="Budget allocation for R&D",
        insight="Too much spend on experimental hardware, reduce by 10%.",
        sentiment=-0.4,
    )

    # 2. Check retrieval
    results = engine.get_intuition_for_context("Security")
    assert len(results) == 1
    assert "zero-trust" in results[0]["insight"]

    # 3. Check drift calculation
    drift = engine.calculate_alignment_drift()
    print(f"Current Drift: {drift}")
    # avg sentiment: (0.8 - 0.4) / 2 = 0.2
    # drift = 1.0 - ((0.2 + 1.0) / 2) = 1.0 - 0.6 = 0.4
    assert abs(drift - 0.4) < 0.001

    # 4. Test Intervention Request (Simulation/Test Mode)
    os.environ["VO3LK3R_TEST_MODE"] = "1"
    choice = await engine.request_human_intervention(
        agent_name="governance_agent",
        problem="Budget cap exceeded by 5%. How to proceed?",
        options=["Halt Workflow", "Request Increase", "Optimize Resources"],
    )

    assert choice == "Halt Workflow"  # Test mode picks first option

    # 5. Test Manual Intervention Resolution
    if "VO3LK3R_TEST_MODE" in os.environ:
        del os.environ["VO3LK3R_TEST_MODE"]

    # Start a request in background
    task = asyncio.create_task(
        engine.request_human_intervention(
            agent_name="agent_x", problem="Ambiguous goal detected.", options=["Clarify", "Abort"]
        )
    )

    # Give it a tiny bit to register the future
    await asyncio.sleep(0.1)

    # Resolve it manually
    intervention_ids = list(engine.pending_interventions.keys())
    assert len(intervention_ids) > 0
    engine.resolve_intervention(intervention_ids[0], "Abort")

    resolved_choice = await task
    assert resolved_choice == "Abort"

    print("SUCCESS: Human-Agent Co-Consciousness Loops verified!")
