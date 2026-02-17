from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.chaos_engine import ChaosEngine


def test_set_intensity_clamps_and_handles_invalid():
    engine = ChaosEngine(intensity="bad")
    assert engine.intensity == 0.0
    engine.set_intensity(2.0)
    assert engine.intensity == 1.0
    engine.set_intensity(-1.0)
    assert engine.intensity == 0.0


@pytest.mark.asyncio
async def test_maybe_inject_failure_latency(monkeypatch):
    engine = ChaosEngine(intensity=1.0)
    monkeypatch.setattr("src.chaos_engine.random.random", lambda: 0.0)
    monkeypatch.setattr("src.chaos_engine.random.choice", lambda _items: "latency")
    monkeypatch.setattr("src.chaos_engine.random.uniform", lambda _a, _b: 2.5)
    slept = {"called": False}

    async def _sleep(_delay):
        slept["called"] = True

    monkeypatch.setattr("src.chaos_engine.asyncio.sleep", _sleep)
    result = await engine.maybe_inject_failure("ctx")
    assert result == "injected_latency_2.5s"
    assert slept["called"] is True


@pytest.mark.asyncio
async def test_maybe_inject_failure_state_corruption_requires_dict_state(monkeypatch):
    engine = ChaosEngine(intensity=1.0)
    monkeypatch.setattr("src.chaos_engine.random.random", lambda: 0.0)
    monkeypatch.setattr("src.chaos_engine.random.choice", lambda _items: "state_corruption")

    bad_target = SimpleNamespace(state="invalid")
    assert await engine.maybe_inject_failure("ctx", bad_target) is None

    good_target = SimpleNamespace(state={"metadata": {"a": 1}})
    result = await engine.maybe_inject_failure("ctx", good_target)
    assert result == "injected_state_corruption"
    assert good_target.state["metadata"]["CORRUPTED_BY_CHAOS"] is True


@pytest.mark.asyncio
async def test_maybe_inject_failure_api_error(monkeypatch):
    engine = ChaosEngine(intensity=1.0)
    monkeypatch.setattr("src.chaos_engine.random.random", lambda: 0.0)
    monkeypatch.setattr("src.chaos_engine.random.choice", lambda _items: "api_error")

    with pytest.raises(RuntimeError):
        await engine.maybe_inject_failure(None)
