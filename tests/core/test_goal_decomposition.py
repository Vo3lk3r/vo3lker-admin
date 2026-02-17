from __future__ import annotations

import pytest

from src.agents.base import AgentConfig
from src.agents.goal_decomposition import GoalDecompositionAgent


class _LLMStub:
    def __init__(self, available=True, response=None):
        self._available = available
        self._response = response if response is not None else {"content": '{"steps": []}'}

    def is_available(self):
        return self._available

    async def generate_async(self, **kwargs):
        return self._response


class _AgentWithCapabilities:
    def get_capabilities(self):
        return ["x", "y"]


@pytest.mark.asyncio
async def test_goal_decomposition_fails_without_goal(monkeypatch):
    monkeypatch.setattr("src.agents.goal_decomposition.LLMClient", lambda: _LLMStub())
    monkeypatch.setattr("src.agents.goal_decomposition.render", lambda *_a, **_k: "prompt")
    agent = GoalDecompositionAgent(AgentConfig(name="gd", agent_type="planner"))
    out = await agent._execute({})
    assert out["status"] == "failure"


@pytest.mark.asyncio
async def test_goal_decomposition_handles_non_dict_payload(monkeypatch):
    monkeypatch.setattr("src.agents.goal_decomposition.LLMClient", lambda: _LLMStub())
    monkeypatch.setattr("src.agents.goal_decomposition.render", lambda *_a, **_k: "prompt")
    agent = GoalDecompositionAgent(AgentConfig(name="gd", agent_type="planner"))
    out = await agent._execute(None)
    assert out["status"] == "failure"


@pytest.mark.asyncio
async def test_goal_decomposition_accepts_dict_llm_content(monkeypatch):
    monkeypatch.setattr(
        "src.agents.goal_decomposition.LLMClient",
        lambda: _LLMStub(response={"content": {"steps": [{"name": "a"}]}}),
    )
    monkeypatch.setattr("src.agents.goal_decomposition.render", lambda *_a, **_k: "prompt")
    agent = GoalDecompositionAgent(AgentConfig(name="gd", agent_type="planner"))
    out = await agent._execute({"goal": "Plan launch", "available_agents": {"a": _AgentWithCapabilities()}})
    assert out["status"] == "success"
    assert out["plan"]["steps"][0]["name"] == "a"


@pytest.mark.asyncio
async def test_goal_decomposition_reports_unavailable_llm(monkeypatch):
    monkeypatch.setattr("src.agents.goal_decomposition.LLMClient", lambda: _LLMStub(available=False))
    monkeypatch.setattr("src.agents.goal_decomposition.render", lambda *_a, **_k: "prompt")
    agent = GoalDecompositionAgent(AgentConfig(name="gd", agent_type="planner"))
    out = await agent._execute({"goal": "Plan launch"})
    assert out["status"] == "failure"
    assert "LLM unavailable" in out["error"]
