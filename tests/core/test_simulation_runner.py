from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.testing.simulation_runner import SimulationRunner


class _Backend:
    def __init__(self, payload):
        self.payload = payload

    def dump(self):
        return self.payload


class _SharedState:
    def __init__(self, payload):
        self.backend = _Backend(payload)


class _Orchestrator:
    def __init__(self, payload, result=None):
        self.shared_state = _SharedState(payload)
        self._result = result or SimpleNamespace(success=True)
        self.calls = []

    async def run_workflow(self, **kwargs):
        self.calls.append(kwargs)
        return self._result


@pytest.mark.asyncio
async def test_fork_state_handles_non_dict_dump():
    o = _Orchestrator(payload="bad")
    runner = SimulationRunner(o)
    fork = await runner.fork_state()
    assert isinstance(fork, object)
    await fork.close()


@pytest.mark.asyncio
async def test_run_speculative_workflow_normalizes_bad_input_shapes():
    o = _Orchestrator(payload={"k": 1}, result=SimpleNamespace(success=True))
    runner = SimulationRunner(o)
    result = await runner.run_speculative_workflow(workflow="bad", initial_state="bad", context_carrier="bad")  # type: ignore[arg-type]
    assert result.success is True
    call = o.calls[0]
    assert call["workflow"] == []
    assert call["initial_state"] is None
    assert call["context_carrier"] is None
