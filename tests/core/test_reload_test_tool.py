from __future__ import annotations

import pytest

from src.tools.autonomous.ReloadTestTool import ReloadTestTool_v2


@pytest.mark.asyncio
async def test_reload_test_tool_execute_default():
    tool = ReloadTestTool_v2()
    assert await tool.execute() == 2


@pytest.mark.asyncio
async def test_reload_test_tool_execute_dict_mode():
    tool = ReloadTestTool_v2()
    out = await tool.execute(as_dict=True, request_id=123)
    assert out == {"version": 2, "request_id": "123"}
