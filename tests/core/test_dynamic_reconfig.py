from __future__ import annotations

import pytest

from src.agents.dynamic_reconfig import DynamicReconfigAgent


@pytest.mark.asyncio
async def test_dynamic_reconfig_execute_normalizes_input():
    agent = DynamicReconfigAgent()
    out = await agent._execute(None)
    assert out["plan"]["tool_name"] == "unknown"
    assert out["plan"]["steps"][0]["action"] == "retry"


@pytest.mark.asyncio
async def test_dynamic_reconfig_execute_handles_non_dict_context():
    agent = DynamicReconfigAgent()
    out = await agent._execute({"diagnosis": "bad", "tool_name": "toolA", "context": "ctx"})
    assert out["plan"]["tool_name"] == "toolA"
    assert out["plan"]["steps"][0]["action"] == "retry"
    assert "raw_prompt" in out


@pytest.mark.asyncio
async def test_dynamic_reconfig_process_returns_agent_result():
    agent = DynamicReconfigAgent()
    result = await agent.process({"diagnosis": {"action": "patch"}, "tool_name": "toolB"})
    assert result.status == "success"
    assert result.output["plan"]["steps"][0]["action"] == "patch"
