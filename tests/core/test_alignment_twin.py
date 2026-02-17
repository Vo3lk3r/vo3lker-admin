from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.governance.alignment_twin import AlignmentTwin


class _Ethics:
    def __init__(self, responses):
        self.responses = responses
        self.calls = 0

    async def assess_action(self, *_args, **_kwargs):
        idx = min(self.calls, len(self.responses) - 1)
        self.calls += 1
        return self.responses[idx]


def _twin(responses):
    t = object.__new__(AlignmentTwin)
    t.monitor = None
    t.ethics_manager = _Ethics(responses)
    return t


@pytest.mark.asyncio
async def test_simulate_workflow_handles_invalid_iterations_and_steps():
    t = _twin([SimpleNamespace(is_safe=True, alignment_score=1.0)])
    out = await t.simulate_workflow(goal="g", steps="bad", iterations=0)  # type: ignore[arg-type]
    assert out["iterations"] == 1
    assert out["risk_probability"] == 0.0
    assert out["status"] == "safe"


@pytest.mark.asyncio
async def test_simulate_workflow_does_not_mutate_input_details(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("src.governance.alignment_twin.random.random", lambda: 0.9)
    details = {"path": "x.txt"}
    steps = [{"agent_type": "a", "details": details}]
    t = _twin([SimpleNamespace(is_safe=True, alignment_score=0.5)])
    await t.simulate_workflow(goal="g", steps=steps, iterations=1)
    assert details["path"] == "x.txt"
    assert "is_shadow_edge_case" not in details


@pytest.mark.asyncio
async def test_simulate_workflow_handles_non_numeric_alignment_score():
    t = _twin([SimpleNamespace(is_safe=False, alignment_score="bad")])
    out = await t.simulate_workflow(goal="g", steps=[{"agent_type": "a", "details": {}}], iterations=1)
    assert out["violations_detected"] == 1
    assert out["simulation_details"][0]["avg_score"] == 0.0
