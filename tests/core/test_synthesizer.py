from __future__ import annotations

import pandas as pd
import pytest

from src.agents.synthesizer import AgentSynthesizer


def _synth() -> AgentSynthesizer:
    s = AgentSynthesizer()
    return s


def test_synthesize_agent_rejects_empty_goal(monkeypatch: pytest.MonkeyPatch):
    s = _synth()
    monkeypatch.setattr(s, "_load_capabilities", lambda: [{"capability_name": "x", "description": "desc"}])
    assert s.synthesize_agent("   ") is None
    assert s.synthesize_agent(None) is None  # type: ignore[arg-type]


def test_synthesize_agent_deduplicates_capabilities(monkeypatch: pytest.MonkeyPatch):
    s = _synth()
    monkeypatch.setattr(
        s,
        "_load_capabilities",
        lambda: [
            {"capability_name": "trend_scan", "description": "market trend analysis"},
            {"capability_name": "trend_scan", "description": "trend anomaly detector"},
            {"capability_name": "pricing", "description": "market pricing model"},
        ],
    )

    agent = s.synthesize_agent("market trend")
    assert agent is not None
    assert agent.config.capabilities == ["trend_scan", "pricing"]
    assert agent.config.name.startswith("Synth_market_")


def test_synthesize_agent_uses_general_fallback(monkeypatch: pytest.MonkeyPatch):
    s = _synth()
    monkeypatch.setattr(
        s,
        "_load_capabilities",
        lambda: [{"capability_name": "other", "description": "unrelated"}],
    )
    agent = s.synthesize_agent("specialized objective")
    assert agent is not None
    assert agent.config.capabilities == ["general_reasoning"]


def test_load_capabilities_filters_non_dict_records(monkeypatch: pytest.MonkeyPatch, tmp_path):
    s = _synth()
    s.capabilities_file = tmp_path / "capabilities.csv"
    s.capabilities_file.write_text("capability_name,description\nx,y\n", encoding="utf-8")

    class _FakeDF:
        def to_dict(self, *_args, **_kwargs):
            return [{"capability_name": "ok"}, "bad", 42]

    monkeypatch.setattr(pd, "read_csv", lambda *_args, **_kwargs: _FakeDF())

    out = s._load_capabilities()
    assert out == [{"capability_name": "ok"}]
