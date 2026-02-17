from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from src.training import test_new_knowledge as mod


class _WorkflowResult:
    def __init__(self):
        self.success = True
        self.execution_order = []


class _OrchestratorStub:
    def __init__(self, agents=None):
        self._agents = agents or {}
        self.registered = []

    def register_agent(self, name, agent):
        self.registered.append((name, agent))
        self._agents[name] = agent

    async def run_autonomous_workflow(self, _plan):
        return _WorkflowResult()


@pytest.mark.asyncio
async def test_test_new_knowledge_registers_goal_without_agentconfig_nameerror(monkeypatch):
    orch = _OrchestratorStub(agents={"LegalNavigatorAgent": object()})
    monkeypatch.setattr(mod, "AgentOrchestrator", lambda: orch)

    fake_goal_module = SimpleNamespace(GoalDecompositionAgent=lambda config: SimpleNamespace(config=config))
    monkeypatch.setitem(sys.modules, "src.agents.goal_decomposition", fake_goal_module)

    await mod.test_legal_knowledge()
    assert any(name == "GoalDecompositionAgent" for name, _ in orch.registered)


@pytest.mark.asyncio
async def test_test_new_knowledge_registers_legal_agent_if_missing(monkeypatch):
    orch = _OrchestratorStub(agents={})
    monkeypatch.setattr(mod, "AgentOrchestrator", lambda: orch)

    fake_impl_module = SimpleNamespace(LegalNavigatorAgent=lambda config: SimpleNamespace(config=config))
    fake_goal_module = SimpleNamespace(GoalDecompositionAgent=lambda config: SimpleNamespace(config=config))
    monkeypatch.setitem(sys.modules, "src.agents.implementations", fake_impl_module)
    monkeypatch.setitem(sys.modules, "src.agents.goal_decomposition", fake_goal_module)

    await mod.test_legal_knowledge()
    registered_names = [name for name, _ in orch.registered]
    assert "LegalNavigatorAgent" in registered_names
