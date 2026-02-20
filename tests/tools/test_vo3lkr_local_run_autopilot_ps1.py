from __future__ import annotations

import subprocess
from pathlib import Path


def _repo() -> Path:
    return Path(__file__).resolve().parents[2]


def test_run_autopilot_health_only_runs() -> None:
    repo = _repo()
    r = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            "vo3lkr_local_system/scripts/run_autopilot.ps1",
            "-ShowHealthOnly",
        ],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode == 0
    assert "Health" in (r.stdout + r.stderr)


def test_run_autopilot_once_exits_nonfatal() -> None:
    repo = _repo()
    r = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            "vo3lkr_local_system/scripts/run_autopilot.ps1",
            "-Once",
            "-SleepSeconds",
            "1",
        ],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode in {0, 20, 30}
