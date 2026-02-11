from __future__ import annotations

from pathlib import Path

import pytest

from src.testing.test_generator import TestGenerator


class _FakeLLM:
    def __init__(self, response):
        self.response = response

    async def generate_async(self, **_kwargs):
        return self.response


def _generator(tmp_path: Path, response):
    g = TestGenerator(llm=_FakeLLM(response))
    g.generated_tests_dir = tmp_path / "generated"
    g.generated_tests_dir.mkdir(parents=True, exist_ok=True)
    return g


@pytest.mark.asyncio
async def test_generate_test_for_file_handles_non_dict_response(tmp_path: Path):
    src = tmp_path / "m.py"
    src.write_text("def x():\n    return 1\n", encoding="utf-8")
    g = _generator(tmp_path, "```python\nassert True\n```")
    out = await g.generate_test_for_file(str(src), "edge")
    assert out.endswith("test_gen_m.py")
    assert Path(out).exists()


@pytest.mark.asyncio
async def test_generate_test_for_file_returns_empty_when_no_content(tmp_path: Path):
    src = tmp_path / "m2.py"
    src.write_text("def y():\n    return 2\n", encoding="utf-8")
    g = _generator(tmp_path, {"content": ""})
    out = await g.generate_test_for_file(str(src), "edge")
    assert out == ""


def test_run_test_returns_error_when_file_missing(tmp_path: Path):
    g = _generator(tmp_path, {"content": "x"})
    out = g.run_test(str(tmp_path / "missing_test.py"))
    assert out["success"] is False
    assert out["exit_code"] == -1
