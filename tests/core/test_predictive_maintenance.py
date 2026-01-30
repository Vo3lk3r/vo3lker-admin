import asyncio
from unittest.mock import patch

import pytest

from src.agents.predictive_maintenance import PredictiveMaintenanceAgent
from src.maintenance_engine import MaintenanceEngine


@pytest.mark.asyncio
async def test_predictive_maintenance_plan_generation():
    """Test that PredictiveMaintenanceAgent generates a plan based on metrics."""
    agent = PredictiveMaintenanceAgent()

    # Mock metrics that should trigger maintenance
    current_metrics = {
        "cache_hit_rate": 80.0,  # Below 85% threshold
        "verify_total_seconds": 0.5,
        "hashing_seconds": 0.1,
        "files_hashed_count": 10,
    }

    # Mock history with rising latency trend
    history = [
        {"metrics": {"verify_total_seconds": 0.1}},
        {"metrics": {"verify_total_seconds": 0.2}},
        {"metrics": {"verify_total_seconds": 0.3}},
        {"metrics": {"verify_total_seconds": 0.4}},
        {"metrics": {"verify_total_seconds": 0.5}},
        {"metrics": {"verify_total_seconds": 0.6}},
        {"metrics": {"verify_total_seconds": 0.7}},
    ]

    input_data = {"current_metrics": current_metrics, "history": history}

    result = await agent.run(input_data)

    assert result.status == "success"
    plan = result.output
    assert plan["maintenance_required"] is True
    assert any(t["type"] == "optimize_cache" for t in plan["tasks"])
    assert any(t["type"] == "clear_stale_locks" for t in plan["tasks"])
    assert plan["prediction_summary"]["latency_trend"] > 0


@pytest.mark.asyncio
async def test_maintenance_engine_execution():
    """Test that MaintenanceEngine executes tasks correctly."""
    engine = MaintenanceEngine()

    # Mock plan
    plan = {
        "tasks": [
            {"type": "optimize_cache", "params": {"force_clear": False}},
            {"type": "clear_stale_locks", "params": {}},
            {"type": "vacuum_state", "params": {}},
        ]
    }

    # Patch hasher and state manager
    with (
        patch.object(engine.hasher, "stats", return_value={"entries": 950}),
        patch.object(engine.hasher, "max_entries", 1000),
    ):
        result = await engine.execute_maintenance_plan(plan)

        assert result["status"] == "completed"
        assert len(result["results"]) == 3
        # Check cache resized because entries > 90%
        assert any(r["task"] == "optimize_cache" and r["action"] == "cache_resized" for r in result["results"])


if __name__ == "__main__":
    asyncio.run(test_predictive_maintenance_plan_generation())
    asyncio.run(test_maintenance_engine_execution())
    print("Phase 99 Validation Successful!")
