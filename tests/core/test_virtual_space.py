from __future__ import annotations

import pytest

from src.optimization.virtual_space import Scenario, SimulationResult, VirtualSpace


class _FakeSimulator:
    async def simulate(self, scenario: Scenario) -> SimulationResult:
        return SimulationResult(
            scenario_id=scenario.id,
            success=True,
            duration_ms=1.0,
            consensus_score=1.0,
            resource_usage=1.0,
        )


@pytest.mark.asyncio
async def test_run_batch_returns_empty_for_empty_input():
    vs = VirtualSpace()
    out = await vs.run_batch([])
    assert out == []


@pytest.mark.asyncio
async def test_start_massive_simulation_handles_zero_and_clears_stale_results():
    vs = VirtualSpace()
    vs.results = [
        SimulationResult(
            scenario_id="old",
            success=True,
            duration_ms=1.0,
            consensus_score=1.0,
            resource_usage=1.0,
        )
    ]
    out = await vs.start_massive_simulation(total_scenarios=0, batch_size=0)
    assert out == []
    assert vs.results == []


@pytest.mark.asyncio
async def test_start_massive_simulation_coerces_invalid_batch_size():
    vs = VirtualSpace(worker_count=0)
    vs.simulator = _FakeSimulator()
    out = await vs.start_massive_simulation(total_scenarios=3, batch_size=0)
    assert vs.worker_count == 1
    assert len(out) == 3
    assert len(vs.results) == 3
