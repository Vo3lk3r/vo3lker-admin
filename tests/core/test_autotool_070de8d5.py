from __future__ import annotations

from pathlib import Path

import pytest

from src.tools.autonomous.autotool_070de8d5 import AutoTool_070de8d5


@pytest.mark.asyncio
async def test_autotool_070de8d5_writes_default_file(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    tool = AutoTool_070de8d5()
    out = await tool.execute()
    path = Path(out)
    assert path.exists()
    assert path.read_text(encoding="utf-8") == "VO3LK3R"


@pytest.mark.asyncio
async def test_autotool_070de8d5_writes_custom_path_and_content(tmp_path: Path):
    tool = AutoTool_070de8d5()
    out = await tool.execute(file_name=str(tmp_path / "x" / "y.txt"), content="abc")
    path = Path(out)
    assert path.exists()
    assert path.read_text(encoding="utf-8") == "abc"
