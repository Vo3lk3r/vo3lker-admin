from __future__ import annotations

import importlib
from pathlib import Path

import pytest


def _load_module():
    mod_path = Path("src/tools/autonomous/scikit-learn.py")
    spec = importlib.util.spec_from_file_location("scikit_learn_tool", mod_path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


@pytest.mark.asyncio
async def test_scikit_learn_tool_returns_default_task():
    mod = _load_module()
    tool = mod.ScikitLearn()
    out = await tool.execute()
    assert out["status"] == "simulated"
    assert out["task"] == "default"


@pytest.mark.asyncio
async def test_scikit_learn_tool_normalizes_task():
    mod = _load_module()
    tool = mod.ScikitLearn()
    out = await tool.execute(task=None)
    assert out["task"] == "default"
