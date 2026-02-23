from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
import sys
import time
from contextlib import suppress
from pathlib import Path
from unittest.mock import patch

from tools.gitguardian_autopilot.guardian import CmdResult, Guardian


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


def _mk_local_repo_dir() -> Path:
    repo = Path(__file__).resolve().parents[2]
    base = repo / ".tmp_test_gitguardian"
    base.mkdir(parents=True, exist_ok=True)
    path = base / f"case_{time.time_ns()}"
    path.mkdir(parents=True, exist_ok=True)
    return path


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


def test_collect_changes_blocks_denied_and_marks_secret_filename() -> None:
    repo = _mk_local_repo_dir()
    try:
        p = repo / "tools" / "secret_token.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("harmlos", encoding="utf-8")
        g = Guardian(repo)
        g._parse_status = lambda: [  # type: ignore[method-assign]
            {"x": "?", "y": "?", "path": "tools/secret_token.txt", "line": "?? tools/secret_token.txt"}
        ]

        out = g._collect_changes()
        assert "tools/secret_token.txt" in out["denied_matches"]
        assert any(f["pfad"] == "tools/secret_token.txt" for f in out["secret_findings"])
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_collect_changes_flags_untracked_outside_allowlist() -> None:
    repo = _mk_local_repo_dir()
    try:
        p = repo / "tmp" / "artifact.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x", encoding="utf-8")
        g = Guardian(repo)
        g._parse_status = lambda: [  # type: ignore[method-assign]
            {"x": "?", "y": "?", "path": "tmp/artifact.txt", "line": "?? tmp/artifact.txt"}
        ]

        out = g._collect_changes()
        assert "tmp/artifact.txt" in out["outside_allowlist"]
        assert "tmp/artifact.txt" in out["untracked_outside"]
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_run_once_stops_on_panic_file() -> None:
    repo = _mk_local_repo_dir()
    try:
        (repo / "AUTOPILOT_OFF").write_text("", encoding="utf-8")
        g = Guardian(repo)
        g.config["autopilot_on"] = True

        rc = g.cmd_run_once()
        assert rc == 0

        status_file = g._today_paths()[0]
        payload = json.loads(status_file.read_text(encoding="utf-8"))
        assert payload["ergebnis"] == "panic_stop"
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_normalize_status_path_removes_wrapping_quotes() -> None:
    repo = _mk_local_repo_dir()
    try:
        g = Guardian(repo)
        assert g._normalize_status_path('"Vo3lk3r Doctor Report.html"') == "Vo3lk3r Doctor Report.html"
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_write_daily_mirrors_status_and_report() -> None:
    repo = _mk_local_repo_dir()
    try:
        mirror = repo / "mirror_out"
        g = Guardian(repo)
        g.config["mirror"] = {"enabled": True, "target_dir": str(mirror)}
        g._write_daily({"modus": "status", "ergebnis": "ok"}, ["# Testreport", "", "- ok"])

        status_name, report_name = g._today_paths()
        assert (mirror / status_name.name).exists()
        assert (mirror / report_name.name).exists()
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_collect_changes_ignores_runtime_paths_from_config() -> None:
    repo = _mk_local_repo_dir()
    try:
        p = repo / "config" / "sovereign_mesh.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{}", encoding="utf-8")
        g = Guardian(repo)
        g._parse_status = lambda: [  # type: ignore[method-assign]
            {"x": " ", "y": "M", "path": "config/sovereign_mesh.json", "line": " M config/sovereign_mesh.json"}
        ]

        out = g._collect_changes()
        assert "config/sovereign_mesh.json" not in out["allowed_candidates"]
        assert "config/sovereign_mesh.json" not in out["outside_allowlist"]
        assert "config/sovereign_mesh.json" not in out["denied_matches"]
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_copy_with_retry_uses_fallback_on_permission_error() -> None:
    repo = _mk_local_repo_dir()
    try:
        g = Guardian(repo)
        src = repo / "src.txt"
        dst = repo / "dst.txt"
        src.write_text("ok", encoding="utf-8")

        calls: list[str] = []

        def fake_copy2(a: Path, b: Path) -> None:
            calls.append(str(b))
            if str(b).endswith("dst.txt"):
                raise PermissionError("locked")
            Path(b).write_text(Path(a).read_text(encoding="utf-8"), encoding="utf-8")

        with patch("tools.gitguardian_autopilot.guardian.shutil.copy2", side_effect=fake_copy2):
            g._copy_with_retry(src, dst, {})

        assert any("__" in Path(c).stem for c in calls)
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_copy_with_retry_uses_local_fallback_when_target_and_timestamp_fail() -> None:
    repo = _mk_local_repo_dir()
    try:
        g = Guardian(repo)
        src = repo / "src.txt"
        dst = repo / "dst.txt"
        src.write_text("ok", encoding="utf-8")
        cfg = {"fallback_dir": "logs/gitguardian_autopilot/mirror_fallback_test"}

        def fake_copy2(_: Path, __: Path) -> None:
            raise PermissionError("locked")

        with (
            patch("tools.gitguardian_autopilot.guardian.shutil.copy2", side_effect=fake_copy2),
            patch.object(Guardian, "_audit", return_value=None),
            suppress(PermissionError),
        ):
            g._copy_with_retry(src, dst, cfg)

        fb = repo / "logs" / "gitguardian_autopilot" / "mirror_fallback_test"
        # Directory creation is the critical behavior we can assert with mocked copy failures.
        assert fb.exists()
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_allowlist_includes_governance_and_codex_paths() -> None:
    repo = _mk_local_repo_dir()
    try:
        g = Guardian(repo)
        assert g._allowed("governance/decisions.jsonl")
        assert g._allowed("governance/decisions_schema.json")
        assert g._allowed("codex/meta_ledger_note.md")
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_c_enforcement_blocks_without_fresh_ledger_entry() -> None:
    repo = _mk_local_repo_dir()
    try:
        g = Guardian(repo)

        def fake_git(*parts: str, check: bool = False) -> CmdResult:
            if list(parts[:2]) == ["diff", "--staged"]:
                return CmdResult(True, "public release and upload", "", 0)
            return CmdResult(True, "", "", 0)

        g._git = fake_git  # type: ignore[method-assign]
        g._load_ledger_entries = lambda: []  # type: ignore[method-assign]

        out = g._enforce_c_decision_logging(["src/release_notes.md"], dt.datetime.now(dt.timezone.utc))
        assert out["required"] is True
        assert out["blocked"] is True
        card = repo / str(out["decision_card"])
        assert card.exists()
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_c_enforcement_allows_with_fresh_matching_ledger_entry() -> None:
    repo = _mk_local_repo_dir()
    try:
        g = Guardian(repo)

        def fake_git(*parts: str, check: bool = False) -> CmdResult:
            if list(parts[:2]) == ["diff", "--staged"]:
                return CmdResult(True, "public release and upload", "", 0)
            return CmdResult(True, "", "", 0)

        g._git = fake_git  # type: ignore[method-assign]
        now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
        g._load_ledger_entries = lambda: [  # type: ignore[method-assign]
            {
                "decision": "public release freigeben",
                "risk_level": "MED",
                "timestamp": now_iso,
                "actor": "MetaCodex",
                "tags": ["public"],
            }
        ]

        out = g._enforce_c_decision_logging(["src/release_notes.md"], dt.datetime.now(dt.timezone.utc))
        assert out["required"] is True
        assert out["blocked"] is False
        assert "ledger_entry" in out
    finally:
        shutil.rmtree(repo, ignore_errors=True)
