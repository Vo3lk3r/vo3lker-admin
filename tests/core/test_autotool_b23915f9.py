from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from src.tools.autonomous.autotool_b23915f9 import AutoTool_b23915f9


@pytest.mark.asyncio
async def test_autotool_b23915f9_default_output(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    tool = AutoTool_b23915f9()
    out = await tool.execute(data="abc")
    expected_hash = hashlib.sha256(b"quantum_abc").hexdigest()
    path = tmp_path / "phase114_test_v2.txt"
    assert path.exists()
    assert expected_hash in path.read_text(encoding="utf-8")
    assert out == f"quantum_hash_{expected_hash[:12]}"


@pytest.mark.asyncio
async def test_autotool_b23915f9_custom_output_and_non_string_input(tmp_path: Path):
    tool = AutoTool_b23915f9()
    out_file = tmp_path / "nested" / "out.txt"
    out = await tool.execute(data={"x": 1}, output_file=str(out_file))
    assert out_file.exists()
    assert out.startswith("quantum_hash_")
