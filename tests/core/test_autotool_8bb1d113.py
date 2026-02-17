from __future__ import annotations

from datetime import datetime

import pytest

from src.tools.autonomous.autotool_8bb1d113 import AutoTool_8bb1d113


def test_format_time_uses_fallback_for_bad_format():
    tool = AutoTool_8bb1d113()
    out = tool._format_time(datetime(2026, 1, 2, 3, 4, 5), "%Q")
    assert out == "2026-01-02 03:04:05"


@pytest.mark.asyncio
async def test_execute_returns_formatted_timestamp(monkeypatch):
    class _DateTimeStub:
        @staticmethod
        def now():
            return datetime(2026, 2, 11, 4, 0, 0)

    monkeypatch.setattr("src.tools.autonomous.autotool_8bb1d113.datetime", _DateTimeStub)
    tool = AutoTool_8bb1d113()
    assert await tool.execute() == "2026-02-11 04:00:00"
