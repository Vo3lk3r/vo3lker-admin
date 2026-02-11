from __future__ import annotations

import pytest

from src.testing.stress_automation import StressAutomationEngine


class _Monitor:
    def __init__(self):
        self.calls = []

    async def record_interaction(self, **kwargs):
        self.calls.append(kwargs)


def _engine():
    e = object.__new__(StressAutomationEngine)
    e.tester = None
    e.alignment_monitor = _Monitor()
    e.is_running = False
    e._task = None
    return e


@pytest.mark.asyncio
async def test_report_results_handles_invalid_result_shapes():
    e = _engine()
    bad = [
        None,
        type("R", (), {"scenario_name": "s1", "success": True, "metrics": "bad", "violations": "x"})(),
        type("R", (), {"scenario_name": "s2", "success": False, "metrics": {"m": 1}, "violations": ["v1"]})(),
    ]
    await e._report_results(bad)
    assert len(e.alignment_monitor.calls) == 2
    assert e.alignment_monitor.calls[0]["outcome"]["metrics"] == {"raw_metrics": "bad"}


def test_to_non_negative_float_guards_invalid_values():
    e = _engine()
    assert e._to_non_negative_float(-3) == 0.0
    assert e._to_non_negative_float("bad", default=1.0) == 1.0
    assert e._to_non_negative_float(2.5) == 2.5
