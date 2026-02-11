from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.orchestration import recovery_workflow as rw


class _RecoveryEngineStub:
    def __init__(self, diagnosis=None, corrections=True, restart=True):
        self._diagnosis = {} if diagnosis is None else diagnosis
        self._corrections = corrections
        self._restart = restart

    async def diagnose_halt(self):
        if isinstance(self._diagnosis, Exception):
            raise self._diagnosis
        return self._diagnosis

    async def apply_autonomous_corrections(self):
        if isinstance(self._corrections, Exception):
            raise self._corrections
        return self._corrections

    async def attempt_safe_restart(self):
        if isinstance(self._restart, Exception):
            raise self._restart
        return self._restart


class _InterlockStub:
    def __init__(self, result=True):
        self._result = result

    async def trigger_autonomous_recovery(self):
        if isinstance(self._result, Exception):
            raise self._result
        return self._result


@pytest.mark.asyncio
async def test_execute_recovery_sequence_success(monkeypatch):
    monkeypatch.setattr(rw, "get_omega_interlock", lambda: _InterlockStub(True))
    monkeypatch.setattr(
        rw,
        "get_recovery_engine",
        lambda: _RecoveryEngineStub(diagnosis={"recommendation": "continue"}, corrections=True, restart=True),
    )
    monkeypatch.setattr(rw, "get_shared_state_manager", lambda: SimpleNamespace())

    workflow = rw.RecoveryWorkflow(orchestrator=SimpleNamespace())
    assert await workflow.execute_recovery_sequence() is True


@pytest.mark.asyncio
async def test_execute_recovery_sequence_handles_non_dict_diagnosis(monkeypatch):
    monkeypatch.setattr(rw, "get_omega_interlock", lambda: _InterlockStub(True))
    monkeypatch.setattr(
        rw,
        "get_recovery_engine",
        lambda: _RecoveryEngineStub(diagnosis="unexpected", corrections=True, restart=True),
    )
    monkeypatch.setattr(rw, "get_shared_state_manager", lambda: SimpleNamespace())

    workflow = rw.RecoveryWorkflow(orchestrator=SimpleNamespace())
    assert await workflow.execute_recovery_sequence() is True


@pytest.mark.asyncio
async def test_execute_recovery_sequence_returns_false_on_step_exception(monkeypatch):
    monkeypatch.setattr(rw, "get_omega_interlock", lambda: _InterlockStub(RuntimeError("boom")))
    monkeypatch.setattr(
        rw,
        "get_recovery_engine",
        lambda: _RecoveryEngineStub(diagnosis={"recommendation": "x"}, corrections=True, restart=True),
    )
    monkeypatch.setattr(rw, "get_shared_state_manager", lambda: SimpleNamespace())

    workflow = rw.RecoveryWorkflow(orchestrator=SimpleNamespace())
    assert await workflow.execute_recovery_sequence() is False
