from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest


def _load_module():
    mod_path = Path("src/tools/autonomous/scikit-learn.py")
    spec = importlib.util.spec_from_file_location("scikit_learn_tool_hyphen", mod_path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


@pytest.mark.asyncio
async def test_scikit_learn_tool_hyphen_file():
    mod = _load_module()
    tool = mod.ScikitLearn()
    out = await tool.execute(task="fit")
    assert out["status"] == "simulated"
    assert out["task"] == "fit"
