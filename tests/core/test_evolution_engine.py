from __future__ import annotations

import pytest

from src.evolution_engine import RecursiveEvolutionEngine


class _FakeLLM:
    def __init__(self, response):
        self.response = response
        self.calls = 0

    async def generate_async(self, **_kwargs):
        self.calls += 1
        return self.response


class _FakeState:
    def __init__(self, should_fail=False):
        self.should_fail = should_fail
        self.calls = []

    async def set(self, key, payload, agent_name=None):
        self.calls.append((key, payload, agent_name))
        if self.should_fail:
            raise RuntimeError("state fail")


class _FakeEfficiency:
    def __init__(self, stats):
        self.stats = stats

    def get_aggregate_stats(self):
        return self.stats


def _engine(response, stats=None, state_fail=False):
    e = object.__new__(RecursiveEvolutionEngine)
    e.llm = _FakeLLM(response)
    e.state = _FakeState(should_fail=state_fail)
    e.efficiency = _FakeEfficiency(stats if stats is not None else {})
    e.optimization_history = []
    return e


@pytest.mark.asyncio
async def test_optimize_agent_prompt_handles_non_dict_efficiency_and_text_response():
    e = _engine(response='{"optimized_prompt":"new","changes_made":["x"]}', stats="bad")
    out = await e.optimize_agent_prompt("AgentA", "old")
    assert out["optimized_prompt"] == "new"
    assert len(e.state.calls) == 1


@pytest.mark.asyncio
async def test_optimize_agent_prompt_fallback_on_invalid_llm_format_and_state_failure():
    e = _engine(response={"content": "not-json"}, stats={}, state_fail=True)
    out = await e.optimize_agent_prompt("AgentB", "old")
    assert out["optimized_prompt"] == "old"
    assert "error" in out


@pytest.mark.asyncio
async def test_run_evolution_cycle_normalizes_exceptions(monkeypatch: pytest.MonkeyPatch):
    e = _engine(response={"content": '{"optimized_prompt":"x"}'})

    async def _maybe_fail(agent_name, current_prompt):
        if "Legal" in agent_name:
            raise RuntimeError("boom")
        return {"optimized_prompt": "ok"}

    monkeypatch.setattr(e, "optimize_agent_prompt", _maybe_fail)
    out = await e.run_evolution_cycle()
    assert len(out) == 3
    assert any(isinstance(item, dict) and item.get("error") == "boom" for item in out)
