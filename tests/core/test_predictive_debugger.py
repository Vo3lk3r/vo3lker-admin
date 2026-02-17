from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from src.governance import predictive_debugger as pd


class _FakeLLM:
    def __init__(self, response):
        self.response = response

    async def generate_async(self, **kwargs):
        return self.response


class _FakeBlackBox:
    def __init__(self, events):
        self._events = events

    def get_chain(self):
        return list(self._events)


def _new_debugger(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, llm_response, events):
    monkeypatch.setattr(pd, "get_black_box", lambda: _FakeBlackBox(events))
    monkeypatch.setattr(pd, "LLMClient", lambda **kwargs: _FakeLLM(llm_response))
    monkeypatch.setattr(pd, "get_hotfix_engine", lambda: SimpleNamespace())
    monkeypatch.setattr(pd, "render", lambda template, **kwargs: template)
    log_path = tmp_path / "training.log"
    return pd.PredictiveDebugger(log_path=str(log_path)), log_path


def test_analyze_recent_logs_detects_patterns(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    dbg, log_path = _new_debugger(monkeypatch, tmp_path, {"content": "{}"}, events=[])
    log_path.write_text("ok line\nCRITICAL timeout occurred\n", encoding="utf-8")
    findings = dbg.analyze_recent_logs()
    assert any(f["type"] == "log_error" for f in findings)
    assert any("timeout" in f["content"].lower() for f in findings)


@pytest.mark.asyncio
async def test_anticipate_failure_returns_no_prediction_without_findings(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    dbg, _ = _new_debugger(monkeypatch, tmp_path, {"content": '{"predicted_failure": true}'}, events=[])
    monkeypatch.setattr(dbg, "analyze_recent_logs", lambda: [])
    out = await dbg.anticipate_failure_with_llm()
    assert out == {"predicted_failure": False, "confidence": 0.0}


@pytest.mark.asyncio
async def test_anticipate_failure_parses_embedded_json(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    dbg, _ = _new_debugger(
        monkeypatch,
        tmp_path,
        {"content": 'prefix {"predicted_failure": true, "confidence": 0.92, "failure_type": "deadlock"} suffix'},
        events=[],
    )
    monkeypatch.setattr(dbg, "analyze_recent_logs", lambda: [{"content": "error: deadlock"}])
    out = await dbg.anticipate_failure_with_llm()
    assert out["predicted_failure"] is True
    assert out["confidence"] == 0.92
    assert out["failure_type"] == "deadlock"


def test_check_state_instability_ignores_malformed_events(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    events = [
        "bad-event",
        {"event_type": "state_mutation", "details": "bad"},
        {"event_type": "state_mutation", "details": {"key": ""}},
    ] + [{"event_type": "state_mutation", "details": {"key": "x"}} for _ in range(11)]
    dbg, _ = _new_debugger(monkeypatch, tmp_path, {"content": "{}"}, events=events)
    findings = dbg.check_state_instability()
    assert len(findings) == 1
    assert findings[0]["key"] == "x"
    assert findings[0]["severity"] == "medium"


def test_get_health_prediction_status(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    dbg, _ = _new_debugger(monkeypatch, tmp_path, {"content": "{}"}, events=[])
    monkeypatch.setattr(dbg, "analyze_recent_logs", lambda: [{"type": "log_error"} for _ in range(7)])
    monkeypatch.setattr(dbg, "check_state_instability", lambda: [{"type": "state_instability"} for _ in range(2)])
    out = dbg.get_health_prediction()
    assert out["health_score"] == 45
    assert out["status"] == "CRITICAL"
