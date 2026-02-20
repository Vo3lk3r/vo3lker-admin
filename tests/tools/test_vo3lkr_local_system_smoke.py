from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def _repo() -> Path:
    return Path(__file__).resolve().parents[2]


def test_router_smoke_routes_public_to_api_gate() -> None:
    repo = _repo()
    r = subprocess.run(
        [
            sys.executable,
            "-m",
            "vo3lkr_local_system.src.router.router",
            "--task-id",
            "smoke-router-001",
            "--text",
            "Bitte YouTube publish vorbereiten",
            "--path",
            "vo3lkr_local_system/inbox/demo.txt",
        ],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode == 0
    assert "api_final_gate" in (r.stdout + r.stderr)


def test_router_rejects_unsafe_path() -> None:
    repo = _repo()
    r = subprocess.run(
        [
            sys.executable,
            "-m",
            "vo3lkr_local_system.src.router.router",
            "--task-id",
            "smoke-router-002",
            "--text",
            "harmlos",
            "--path",
            "../outside.txt",
        ],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode == 0
    assert "manual_review" in (r.stdout + r.stderr)


def test_scheduler_once_exits_cleanly() -> None:
    repo = _repo()
    r = subprocess.run(
        [sys.executable, "-m", "vo3lkr_local_system.src.jobs.scheduler", "--once", "--sleep-seconds", "1"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode == 0
    assert "Scheduler beendet" in (r.stdout + r.stderr)
