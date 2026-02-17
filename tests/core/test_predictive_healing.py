from __future__ import annotations

import pytest

from src.optimization.predictive_healing import PredictiveSelfHealingEngine


class _State:
    def __init__(self, status, last_action=None):
        self.status = status
        self.last_action = last_action
        self.set_calls = []

    def get(self, key):
        if key == "global:interlock:status":
            return self.status
        if key == "global:healing:last_action":
            return self.last_action
        return None

    async def set(self, key, value):
        self.set_calls.append((key, value))
        if key == "global:healing:last_action":
            self.last_action = value


class _Monitor:
    def __init__(self, metrics):
        self.metrics = metrics

    def get_drift_metrics(self):
        return self.metrics


class _SelfCorrection:
    def __init__(self, suggestions):
        self.suggestions = suggestions
        self.applied = []

    async def suggest_corrections(self, _diag):
        return self.suggestions

    async def apply_correction(self, suggestion):
        self.applied.append(suggestion)


class _Recovery:
    def __init__(self, diagnosis):
        self.diagnosis = diagnosis
        self.corrected = 0
        self.restarted = 0

    async def diagnose_halt(self):
        return self.diagnosis

    async def apply_autonomous_corrections(self):
        self.corrected += 1

    async def attempt_safe_restart(self):
        self.restarted += 1


def _engine(status, metrics, suggestions=None, diagnosis=None, last_action=None):
    e = object.__new__(PredictiveSelfHealingEngine)
    e.state_manager = _State(status=status, last_action=last_action)
    e.alignment_monitor = _Monitor(metrics=metrics)
    e.self_correction = _SelfCorrection(suggestions=suggestions if suggestions is not None else [])
    e.recovery = _Recovery(diagnosis=diagnosis if diagnosis is not None else {})
    e._initialized = True
    return e


@pytest.mark.asyncio
async def test_check_and_heal_handles_non_dict_metrics_and_suggestions():
    e = _engine(status="STABLE", metrics="bad", suggestions="bad")
    await e.check_and_heal()
    assert e.state_manager.set_calls == []
    assert e.self_correction.applied == []


@pytest.mark.asyncio
async def test_check_and_heal_preemptive_path_applies_corrections():
    e = _engine(status="STABLE", metrics={"drift_probability": "0.9"}, suggestions=[{"x": 1}, {"x": 2}])
    await e.check_and_heal()
    assert len(e.self_correction.applied) == 2
    assert any(call[0] == "global:healing:last_action" for call in e.state_manager.set_calls)


@pytest.mark.asyncio
async def test_check_and_heal_reactive_path_with_bad_last_action():
    e = _engine(
        status="HALTED",
        metrics={"drift_probability": 0.1},
        diagnosis={"suggested_corrections": ["fix"]},
        last_action="bad-shape",
    )
    await e.check_and_heal()
    assert e.recovery.corrected == 1
    assert e.recovery.restarted == 1
