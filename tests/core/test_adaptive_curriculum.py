from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from src.optimization.adaptive_curriculum import AdaptiveCurriculumEngine


class _FakeLLM:
    def __init__(self, response):
        self.response = response

    async def generate_async(self, **_kwargs):
        return self.response


class _FakeMemory:
    def __init__(self, results):
        self.results = results

    def search(self, *_args, **_kwargs):
        return self.results


def _engine(results, response):
    e = object.__new__(AdaptiveCurriculumEngine)
    e.llm = _FakeLLM(response)
    e.memory = _FakeMemory(results)
    e.base_goals = ["fallback goal"]
    return e


@pytest.mark.asyncio
async def test_generate_next_goal_handles_non_list_memory_and_invalid_response():
    e = _engine(results="bad-shape", response="tiny")
    out = await e.generate_next_goal(blindspots=["src/a.py", "", None])
    assert out == "fallback goal"


@pytest.mark.asyncio
async def test_generate_next_goal_uses_first_filtered_line():
    e = _engine(
        results=[SimpleNamespace(content="run: ok")],
        response={"content": 'Goal: Improve retries\nsrc/foo.py\n{"bad": true}'},
    )
    out = await e.generate_next_goal()
    assert out == "Improve retries"


@pytest.mark.asyncio
async def test_generate_edge_cases_handles_non_dict_response(tmp_path: Path):
    code_file = tmp_path / "sample.py"
    code_file.write_text("print('ok')", encoding="utf-8")
    e = _engine(results=[], response="edge-case list")
    out = await e.generate_edge_cases_for_blindspot(str(code_file))
    assert out == "edge-case list"
