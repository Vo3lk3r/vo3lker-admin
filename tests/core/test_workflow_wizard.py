from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.orchestration import workflow_wizard as ww


def _wizard(tmp_path: Path):
    w = ww.WorkflowWizard()
    w.root_dir = tmp_path
    w.workflow_dir = tmp_path / "workflows"
    w.workflow_dir.mkdir(parents=True, exist_ok=True)
    w.agents_md = tmp_path / "AGENTS.md"
    return w


def test_slugify_workflow_id_fallback():
    assert ww.WorkflowWizard._slugify_workflow_id("My Workflow 1") == "my_workflow_1"
    assert ww.WorkflowWizard._slugify_workflow_id("  ") == "workflow"


def test_build_and_save_workflow_success(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    w = _wizard(tmp_path)
    monkeypatch.setattr(
        ww,
        "validate_workflow",
        lambda *_args, **_kwargs: SimpleNamespace(ok=True, normalized={"id": "my_wf", "steps": []}, errors=[]),
    )
    ok, result = w.build_and_save_workflow("My Wf", "desc", [], {"GeneralistAgent"})
    assert ok is True
    path = result
    assert isinstance(path, Path)
    assert path.exists()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["id"] == "my_wf"


def test_build_and_save_workflow_returns_validation_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    w = _wizard(tmp_path)
    monkeypatch.setattr(
        ww,
        "validate_workflow",
        lambda *_args, **_kwargs: SimpleNamespace(ok=False, normalized={}, errors=["bad step"]),
    )
    ok, result = w.build_and_save_workflow("X", "d", [], {"GeneralistAgent"})
    assert ok is False
    assert result == ["bad step"]
