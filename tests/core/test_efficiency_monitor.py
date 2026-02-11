from __future__ import annotations

import pytest

from src.governance import efficiency as eff


class _FakeState:
    def __init__(self, should_fail: bool = False):
        self.should_fail = should_fail
        self.calls = 0

    async def set(self, *_args, **_kwargs):
        self.calls += 1
        if self.should_fail:
            raise RuntimeError("state set failed")


class _FakeLLM:
    def __init__(self, response):
        self.response = response

    async def generate_async(self, **_kwargs):
        return self.response


def _monitor(state, llm):
    m = object.__new__(eff.EfficiencyMonitor)
    m.state = state
    m.history = []
    m.llm = llm
    return m


@pytest.mark.asyncio
async def test_record_workflow_efficiency_coerces_inputs_and_handles_state_failure():
    monitor = _monitor(_FakeState(should_fail=True), _FakeLLM({"content": "{}"}))

    await monitor.record_workflow_efficiency(
        workflow_id=None,
        tokens_in="5",
        tokens_out="-3",
        cost="-1.25",
        duration="bad",
        success="yes",
    )

    assert len(monitor.history) == 1
    metric = monitor.history[0]
    assert metric.workflow_id == "unknown_workflow"
    assert metric.tokens_input == 5
    assert metric.tokens_output == 0
    assert metric.cost_usd == 0.0
    assert metric.duration_sec == 0.0
    assert metric.success is True


@pytest.mark.asyncio
async def test_get_optimization_advice_parses_dict_content(monkeypatch: pytest.MonkeyPatch):
    monitor = _monitor(_FakeState(), _FakeLLM({"content": {"recommendation": "reduce prompts"}}))
    monitor.history.append(
        eff.EfficiencyMetric(
            workflow_id="wf1",
            tokens_input=100,
            tokens_output=20,
            cost_usd=0.2,
            duration_sec=1.0,
            success=True,
        )
    )
    monkeypatch.setattr(eff, "render", lambda template, **kwargs: template)

    advice = await monitor.get_optimization_advice()
    assert advice["recommendation"] == "reduce prompts"
