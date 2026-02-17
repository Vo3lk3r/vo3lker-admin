from __future__ import annotations

import pytest

from src.optimization.self_correction import SelfCorrectionEngine


class _FakeState:
    def __init__(self, should_fail: bool = False):
        self.should_fail = should_fail
        self.calls = []

    async def set(self, key, value):
        self.calls.append((key, value))
        if self.should_fail:
            raise RuntimeError("state write failed")


class _FakeAlignment:
    def __init__(self, history):
        self.history = history
        self.saved = 0

    def _save_history(self):
        self.saved += 1


def _engine(state=None, alignment=None):
    e = object.__new__(SelfCorrectionEngine)
    e.state_manager = state or _FakeState()
    e.alignment_monitor = alignment or _FakeAlignment([])
    e.settings = type("S", (), {"cost_max_input_tokens": 1000})()
    return e


@pytest.mark.asyncio
async def test_suggest_corrections_handles_malformed_input():
    engine = _engine()
    assert await engine.suggest_corrections("bad") == []

    out = await engine.suggest_corrections(
        {"primary_reason": "Drift", "drift_metrics": {"drift_probability": "0.9 and rising"}}
    )
    assert len(out) == 2
    assert out[0]["type"] == "state_reset"


@pytest.mark.asyncio
async def test_apply_correction_guards_bad_payloads_and_missing_fields():
    engine = _engine()
    assert await engine.apply_correction("bad") is False
    assert await engine.apply_correction({"type": "parameter_adjustment", "target": "x"}) is False


@pytest.mark.asyncio
async def test_apply_correction_state_reset_and_parameter_adjustment():
    alignment = _FakeAlignment(history=[1, 2, 3, 4])
    state = _FakeState()
    engine = _engine(state=state, alignment=alignment)

    ok_reset = await engine.apply_correction(
        {"type": "state_reset", "target": "alignment_history", "action": "clear_recent"}
    )
    assert ok_reset is True
    assert alignment.history == [1, 2]
    assert alignment.saved == 1

    ok_param = await engine.apply_correction(
        {
            "type": "parameter_adjustment",
            "target": "ethics_agent",
            "parameter": "temperature",
            "suggested_value": 0.1,
        }
    )
    assert ok_param is True
    assert state.calls == [("config:overrides:ethics_agent:temperature", 0.1)]


@pytest.mark.asyncio
async def test_apply_correction_returns_false_on_state_failure():
    engine = _engine(state=_FakeState(should_fail=True))
    ok = await engine.apply_correction(
        {"type": "parameter_adjustment", "target": "global", "parameter": "limit", "suggested_value": 5}
    )
    assert ok is False
