from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.training.autonomous_trainer import AutonomousTrainer


class _FakeOrchestrator:
    def __init__(self, result):
        self._result = result
        self.calls = []

    async def run_workflow(self, workflow, initial_state):
        self.calls.append((workflow, initial_state))
        return self._result


class _FakeEvolution:
    def __init__(self, should_raise=False):
        self.should_raise = should_raise
        self.calls = 0

    async def run_evolution_cycle(self):
        self.calls += 1
        if self.should_raise:
            raise RuntimeError("evo failed")
        return {"status": "ok"}


def _make_trainer(tmp_path: Path, result, *, evo_raises: bool = False) -> AutonomousTrainer:
    trainer = AutonomousTrainer.__new__(AutonomousTrainer)
    trainer.orchestrator = _FakeOrchestrator(result)
    trainer.evolution_engine = _FakeEvolution(should_raise=evo_raises)
    trainer.results_dir = tmp_path / "results"
    trainer.results_dir.mkdir(parents=True, exist_ok=True)
    trainer.training_pool = [("goal x", ["generalist"])]
    return trainer


@pytest.mark.asyncio
async def test_run_round_writes_result_and_returns_success(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    result = SimpleNamespace(success=True, total_duration_seconds=1.23, agent_results={"a": {"x": 1}}, error=None)
    trainer = _make_trainer(tmp_path, result)
    monkeypatch.setattr("src.training.autonomous_trainer.random.choice", lambda pool: pool[0])

    ok = await trainer.run_round(1)
    assert ok is True
    out_file = trainer.results_dir / "round_1_result.json"
    payload = json.loads(out_file.read_text(encoding="utf-8"))
    assert payload["success"] is True
    assert payload["duration"] == 1.23
    assert trainer.evolution_engine.calls == 0


@pytest.mark.asyncio
async def test_run_round_evolution_failure_does_not_fail_round(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    result = SimpleNamespace(success=True, total_duration_seconds=0.4, agent_results={}, error=None)
    trainer = _make_trainer(tmp_path, result, evo_raises=True)
    monkeypatch.setattr("src.training.autonomous_trainer.random.choice", lambda pool: pool[0])

    ok = await trainer.run_round(5)
    assert ok is True
    assert trainer.evolution_engine.calls == 1


@pytest.mark.asyncio
async def test_train_counts_successes_and_generates_report(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    result = SimpleNamespace(success=True, total_duration_seconds=0.1, agent_results={}, error=None)
    trainer = _make_trainer(tmp_path, result)

    calls = {"rounds": 0, "report": None}

    async def _fake_run_round(i: int):
        calls["rounds"] += 1
        return i % 2 == 0

    def _fake_report(total, success, duration):
        calls["report"] = (total, success, isinstance(duration, timedelta))

    trainer.run_round = _fake_run_round
    trainer.generate_report = _fake_report

    async def _no_sleep(_: float):
        return None

    monkeypatch.setattr("src.training.autonomous_trainer.asyncio.sleep", _no_sleep)

    await trainer.train(total_rounds=4)
    assert calls["rounds"] == 4
    assert calls["report"] == (4, 2, True)


def test_generate_report_creates_markdown(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    trainer = _make_trainer(
        tmp_path, SimpleNamespace(success=True, total_duration_seconds=0.1, agent_results={}, error=None)
    )
    out_docs = tmp_path / "docs"

    class _FakePath(type(Path())):
        pass

    # Redirect report path into tmp dir by patching Path used in module scope.
    def _path_factory(value: str):
        if value == "docs/reports/TRAINING_REPORT_50_ROUNDS.md":
            return out_docs / "reports" / "TRAINING_REPORT_50_ROUNDS.md"
        return Path(value)

    monkeypatch.setattr("src.training.autonomous_trainer.Path", _path_factory)
    trainer.generate_report(10, 7, timedelta(seconds=12))
    report_path = out_docs / "reports" / "TRAINING_REPORT_50_ROUNDS.md"
    assert report_path.exists()
    text = report_path.read_text(encoding="utf-8")
    assert "Gesamtrunden" in text
    assert "**Erfolgreich**: 7" in text
