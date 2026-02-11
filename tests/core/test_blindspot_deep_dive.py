from __future__ import annotations

from pathlib import Path

from src.training import blindspot_deep_dive as bdd


def test_get_all_agent_files_handles_missing_directory(monkeypatch):
    monkeypatch.setattr(bdd, "Path", lambda *_args, **_kwargs: Path("does_not_exist_dir"))
    out = bdd.get_all_agent_files()
    assert out == []


def test_check_phantom_agents_handles_missing_agents_md(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    out = bdd.check_phantom_agents({"src.agents.a": {"status": "loadable", "classes": ["AgentA"]}})
    assert out == []


def test_check_phantom_agents_ignores_invalid_input_shapes(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "AGENTS.md").write_text("AgentA", encoding="utf-8")
    out = bdd.check_phantom_agents({"x": "bad", "y": {"status": "loadable", "classes": "bad"}})
    assert out == []
