from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.agent_orchestrator import WorkflowResult
from src.orchestration import global_manager as gm


class _FakeLLM:
    def __init__(self, available: bool = True, response=None):
        self._available = available
        self._response = response if response is not None else {"content": '{"steps":[]}'}

    def is_available(self) -> bool:
        return self._available

    async def generate_async(self, **kwargs):
        return self._response


class _FakeOrchestrator:
    def __init__(self):
        self.registered = []
        self.synth_calls = []

    def _synthesize_agent(self, step_id: str, agent_name: str):
        self.synth_calls.append((step_id, agent_name))
        return {"kind": "local", "step_id": step_id, "agent_name": agent_name}

    def register_agent(self, name: str, agent):
        self.registered.append((name, agent))

    async def run_workflow(self, workflow, initial_state=None):
        return WorkflowResult(
            success=True,
            agent_results={},
            execution_order=list(workflow),
            total_duration_seconds=0.0,
        )


@dataclass
class _FakeMonitor:
    status: str
    avg_alignment: float

    def get_drift_metrics(self):
        return {"status": self.status, "avg_alignment": self.avg_alignment}


def _setup_manager(monkeypatch: pytest.MonkeyPatch, llm: _FakeLLM) -> gm.GlobalWorkflowManager:
    monkeypatch.setattr(
        gm,
        "settings",
        SimpleNamespace(repo_root=Path("C:/repo"), federated_repos=[Path("C:/repo_remote")]),
    )
    local_orch = _FakeOrchestrator()
    monkeypatch.setattr(gm, "AgentOrchestrator", lambda: _FakeOrchestrator())
    monkeypatch.setattr(gm, "LLMClient", lambda: llm)
    manager = gm.GlobalWorkflowManager()
    manager.local_orchestrator = local_orch
    return manager


@pytest.mark.asyncio
async def test_decompose_falls_back_when_llm_unavailable(monkeypatch: pytest.MonkeyPatch):
    manager = _setup_manager(monkeypatch, _FakeLLM(available=False))
    steps = await manager.decompose_and_assign("ship feature")
    assert steps == [{"agent": "generalist", "node": "local", "task": "ship feature"}]


def test_sanitize_llm_steps_filters_invalid_and_applies_alias(monkeypatch: pytest.MonkeyPatch):
    manager = _setup_manager(monkeypatch, _FakeLLM())
    raw_steps = [
        {"agent": "ads_manager", "node": "local", "task": "a"},
        {"agent": "bad_agent", "node": "local", "task": "b"},
        {"agent": "generalist", "node": "missing", "task": "c"},
        {"agent": "generalist", "node": "local", "task": ""},
        "not-a-dict",
    ]
    out = manager._sanitize_llm_steps(raw_steps, "fallback-goal")
    assert out == [
        {"agent": "AdsManagerAgent", "node": "local", "task": "a"},
        {"agent": "generalist", "node": "local", "task": "fallback-goal"},
    ]


@pytest.mark.asyncio
async def test_run_global_workflow_interlock_danger(monkeypatch: pytest.MonkeyPatch):
    manager = _setup_manager(monkeypatch, _FakeLLM())
    monkeypatch.setattr(gm, "get_alignment_monitor", lambda: _FakeMonitor(status="danger", avg_alignment=0.12))
    res = await manager.run_global_workflow([{"agent": "generalist", "node": "local"}])
    assert res.success is False
    assert res.execution_order == []
    assert "SAFETY INTERLOCK ACTIVE" in (res.error or "")


@pytest.mark.asyncio
async def test_run_global_workflow_registers_local_and_remote(monkeypatch: pytest.MonkeyPatch):
    manager = _setup_manager(monkeypatch, _FakeLLM())
    monkeypatch.setattr(gm, "get_alignment_monitor", lambda: _FakeMonitor(status="ok", avg_alignment=0.9))

    created_proxies = []

    class _FakeRemoteProxy:
        def __init__(self, config, repo_path):
            self.config = config
            self.repo_path = repo_path
            created_proxies.append(self)

    monkeypatch.setattr(gm, "RemoteAgentProxy", _FakeRemoteProxy)

    res = await manager.run_global_workflow(
        [
            {"agent": "generalist", "node": "local"},
            {"agent": "generalist", "node": "repo_remote"},
        ]
    )

    assert res.success is True
    assert res.execution_order == ["local_generalist_0", "repo_remote_generalist_1"]
    assert manager.local_orchestrator.synth_calls == [("local_generalist_0", "generalist")]
    assert len(created_proxies) == 1
    assert created_proxies[0].repo_path == Path("C:/repo_remote")
