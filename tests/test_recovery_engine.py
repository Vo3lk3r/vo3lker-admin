import asyncio
import sys
from pathlib import Path

import pytest

import src.recovery_engine as recovery_engine


class DummyWorkflow:
    def __init__(self, result: bool):
        self._result = result

    async def execute_recovery_sequence(self) -> bool:
        return self._result


def _run_main(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, result: bool) -> int:
    monkeypatch.setenv("VO3LK3R_ENV", "dev")
    monkeypatch.setenv("VO3LK3R_REPO_ROOT", str(tmp_path))
    monkeypatch.delenv("VO3LK3R_RUN_ID", raising=False)
    monkeypatch.delenv("VO3LKR_RUN_ID", raising=False)

    monkeypatch.setattr(recovery_engine, "get_recovery_workflow", lambda _: DummyWorkflow(result))
    monkeypatch.setattr(recovery_engine, "get_orchestrator", lambda: object())

    monkeypatch.setattr(sys, "argv", ["recovery_engine.py", "--env", "dev", "--reason", "test", "--max-attempts", "1"])

    with pytest.raises(SystemExit) as excinfo:
        asyncio.run(recovery_engine.main())

    return int(excinfo.value.code)


def test_recovery_engine_success_exit_code(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    code = _run_main(monkeypatch, tmp_path, result=True)
    assert code == 0

    audit_log = tmp_path / "registers" / "audit_log.csv"
    assert audit_log.exists()
    contents = audit_log.read_text(encoding="utf-8")
    assert "Run ID allocated" in contents


def test_recovery_engine_failure_exit_code(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    code = _run_main(monkeypatch, tmp_path, result=False)
    assert code == 1

    audit_log = tmp_path / "registers" / "audit_log.csv"
    assert audit_log.exists()
