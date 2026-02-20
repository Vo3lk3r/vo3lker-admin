from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def _run(cmd: str) -> subprocess.CompletedProcess[str]:
    repo = Path(__file__).resolve().parents[2]
    guardian = repo / "tools" / "gitguardian_autopilot" / "guardian.py"
    return subprocess.run(
        [sys.executable, str(guardian), cmd],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )


def test_status_runs_without_crash() -> None:
    r = _run("status")
    assert r.returncode in {0, 2}


def test_doctor_runs_without_crash() -> None:
    r = _run("doctor")
    assert r.returncode in {0, 2}


def test_scan_runs_without_crash() -> None:
    r = _run("scan")
    assert r.returncode in {0, 2}


def test_plan_runs_without_crash() -> None:
    r = _run("plan")
    assert r.returncode in {0, 2}
