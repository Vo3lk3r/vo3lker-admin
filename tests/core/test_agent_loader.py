from __future__ import annotations

from src.agents.base import AgentConfig
from src.utils.agent_loader import DynamicAgentLoader


class _LLMStub:
    def __init__(self, payload):
        self._payload = payload

    async def generate_async(self, system_prompt: str, user_prompt: str):
        return self._payload


async def _run_execute(agent, input_data):
    return await agent._execute(input_data)


def test_create_agent_class_defaults_empty_agent_type():
    cls = DynamicAgentLoader.create_agent_class("")
    assert cls.__name__ == "GeneralistAgent"


def test_instantiate_dynamic_agent_normalizes_agent_type(monkeypatch):
    monkeypatch.setattr("src.utils.agent_loader.LLMClient", lambda: _LLMStub({"content": "ok"}))
    monkeypatch.setattr("src.utils.agent_loader.render", lambda *args, **kwargs: "prompt")

    agent = DynamicAgentLoader.instantiate_dynamic_agent(name="n1", agent_type="  ")
    assert agent.config.agent_type == "generalist"


def test_dynamic_agent_execute_handles_non_dict_inputs_and_response(monkeypatch):
    monkeypatch.setattr("src.utils.agent_loader.LLMClient", lambda: _LLMStub("raw-text"))
    monkeypatch.setattr("src.utils.agent_loader.render", lambda *args, **kwargs: "prompt")

    cls = DynamicAgentLoader.create_agent_class("ops")
    agent = cls(AgentConfig(name="ops-1", agent_type="ops"))

    result = __import__("asyncio").run(_run_execute(agent, None))
    assert result["status"] == "success"
    assert result["output"] == "raw-text"
    assert result["agent_type"] == "ops"
