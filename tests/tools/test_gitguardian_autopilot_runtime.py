from __future__ import annotations

import os
import time
from pathlib import Path

from tools.gitguardian_autopilot.guardian import Guardian


def _make_repo(tmp_path: Path) -> Guardian:
    (tmp_path / ".git").mkdir(parents=True, exist_ok=True)
    return Guardian(tmp_path)


def test_lock_acquire_is_exclusive(tmp_path: Path) -> None:
    g = _make_repo(tmp_path)
    ok1, lock = g._acquire_lock()
    ok2, _ = g._acquire_lock()
    assert ok1 is True
    assert ok2 is False
    g._release_lock(lock)


def test_stale_lock_is_reclaimed(tmp_path: Path) -> None:
    g = _make_repo(tmp_path)
    lock = tmp_path / "AUTOPILOT_LOCK"
    lock.write_text("old", encoding="utf-8")
    g.config["safety"]["lock_stale_seconds"] = 1
    old = time.time() - 120
    os.utime(lock, (old, old))
    ok, _ = g._acquire_lock()
    assert ok is True


def test_run_once_with_active_lock_returns_3(tmp_path: Path) -> None:
    g = _make_repo(tmp_path)
    (tmp_path / "AUTOPILOT_LOCK").write_text("busy", encoding="utf-8")
    assert g.cmd_run_once() == 3


def test_run_once_panic_short_circuits(tmp_path: Path, monkeypatch) -> None:
    g = _make_repo(tmp_path)
    g.config["autopilot_on"] = True
    (tmp_path / "AUTOPILOT_OFF").write_text("stop", encoding="utf-8")

    def fail_stage(_: list[str]) -> list[str]:
        raise AssertionError("stage should not be reached when panic is active")

    monkeypatch.setattr(g, "_stage_safe", fail_stage)
    assert g.cmd_run_once() == 0
