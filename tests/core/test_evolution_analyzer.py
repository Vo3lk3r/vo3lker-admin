from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from src.optimization.evolution_analyzer import EvolutionAnalyzer


class _FakeMemory:
    def __init__(self, results):
        self.results = results

    def search(self, *_args, **_kwargs):
        return self.results


class _FakeLLM:
    def __init__(self, response):
        self.response = response

    async def generate_async(self, **_kwargs):
        return self.response


def _analyzer(tmp_path: Path, results, response):
    a = object.__new__(EvolutionAnalyzer)
    a.memory = _FakeMemory(results)
    a.llm = _FakeLLM(response)
    a.learnings_file = tmp_path / "LEARNINGS.md"
    return a


@pytest.mark.asyncio
async def test_analyze_latest_results_handles_non_list_memory():
    a = _analyzer(Path("."), results="bad", response={"content": "x"})
    out = await a.analyze_latest_results(limit="bad")  # type: ignore[arg-type]
    assert out == "No data for analysis."


@pytest.mark.asyncio
async def test_analyze_latest_results_handles_invalid_result_shapes(tmp_path: Path):
    results = [SimpleNamespace(metadata="bad", content=None), SimpleNamespace(metadata={"goal": "g"}, content="abc")]
    a = _analyzer(tmp_path, results=results, response="report text")
    out = await a.analyze_latest_results(limit=2)
    assert out == "report text"
    assert a.learnings_file.exists()
    content = a.learnings_file.read_text(encoding="utf-8")
    assert "Evolution Report" in content


def test_update_learnings_md_handles_write_errors(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    a = _analyzer(tmp_path, results=[], response={"content": ""})

    def _boom(*_args, **_kwargs):
        raise OSError("disk full")

    monkeypatch.setattr("builtins.open", _boom)
    a._update_learnings_md("x")  # should not raise
