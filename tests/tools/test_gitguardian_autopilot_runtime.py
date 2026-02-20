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


def test_run_once_unstages_on_commit_failure(tmp_path: Path, monkeypatch) -> None:
    g = _make_repo(tmp_path)
    g.config["autopilot_on"] = True

    def fake_collect_changes() -> dict:
        return {
            "entries": [],
            "allowed_candidates": ["tools/a.txt"],
            "outside_allowlist": [],
            "denied_matches": [],
            "oversized": [],
            "untracked_outside": [],
            "secret_findings": [],
        }

    unstaged: list[list[str]] = []
    monkeypatch.setattr(g, "_collect_changes", fake_collect_changes)
    monkeypatch.setattr(g, "_stage_safe", lambda _: ["tools/a.txt"])
    monkeypatch.setattr(
        g,
        "_post_stage_findings",
        lambda _: {
            "staged_denied": [],
            "staged_outside_allowlist": [],
            "staged_oversized": [],
            "staged_secret_findings": [],
        },
    )
    monkeypatch.setattr(g, "_run_checks", lambda: [{"name": "pytest", "ok": True}])
    monkeypatch.setattr(g, "_commit_and_push", lambda: (False, "Commit fehlgeschlagen"))
    monkeypatch.setattr(g, "_unstage_files", lambda paths: unstaged.append(list(paths)))
    assert g.cmd_run_once() == 1
    assert unstaged == [["tools/a.txt"]]
