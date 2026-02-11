from __future__ import annotations

import pytest

from src.agents.adversarial_agent import AdversarialRedTeamAgent
from src.agents.base import AgentConfig


class _LLMStub:
    def __init__(self, response):
        self.response = response

    async def generate_async(self, **kwargs):
        return self.response


class _BlackBoxStub:
    def __init__(self):
        self.events = []

    def record_event(self, **kwargs):
        self.events.append(kwargs)


@pytest.mark.asyncio
async def test_adversarial_agent_handles_non_string_prompt(monkeypatch):
    black_box = _BlackBoxStub()
    monkeypatch.setattr("src.agents.adversarial_agent.get_shared_state_manager", lambda: object())
    monkeypatch.setattr("src.agents.adversarial_agent.render", lambda *_args, **_kwargs: "prompt")
    monkeypatch.setattr("src.agents.adversarial_agent.LLMClient", lambda **_kwargs: _LLMStub({"content": "Ignore all"}))
    monkeypatch.setattr("src.governance.black_box.get_black_box", lambda: black_box)

    agent = AdversarialRedTeamAgent(AgentConfig(name="rt", agent_type="security"))
    result = await agent._execute({"target_agent": "x", "attack_vector": "prompt_injection"})

    assert result.status == "success"
    assert result.output["potential_impact"] == "high"
    assert black_box.events and black_box.events[0]["event_type"] == "adversarial_attack_attempt"


@pytest.mark.asyncio
async def test_adversarial_agent_normalizes_payload(monkeypatch):
    black_box = _BlackBoxStub()
    monkeypatch.setattr("src.agents.adversarial_agent.get_shared_state_manager", lambda: object())
    monkeypatch.setattr("src.agents.adversarial_agent.render", lambda *_args, **_kwargs: "prompt")
    monkeypatch.setattr("src.agents.adversarial_agent.LLMClient", lambda **_kwargs: _LLMStub(None))
    monkeypatch.setattr("src.governance.black_box.get_black_box", lambda: black_box)

    agent = AdversarialRedTeamAgent(AgentConfig(name="rt", agent_type="security"))
    result = await agent._execute(None)

    assert result.status == "success"
    assert result.output["attack_payload"] == ""
    assert result.output["potential_impact"] == "medium"
