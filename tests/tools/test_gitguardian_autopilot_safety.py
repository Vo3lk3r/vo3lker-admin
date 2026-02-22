from __future__ import annotations

import re
from pathlib import Path

from tools.gitguardian_autopilot import guardian as guardian_mod
from tools.gitguardian_autopilot.guardian import CmdResult, Guardian


def _make_repo(tmp_path: Path) -> Guardian:
    (tmp_path / ".git").mkdir(parents=True, exist_ok=True)
    return Guardian(tmp_path)


def test_denied_glob_matches_root_env(tmp_path: Path) -> None:
    g = _make_repo(tmp_path)
    assert g._denied(".env")
    assert g._denied(".env.local")


def test_post_stage_findings_scans_staged_diff(tmp_path: Path, monkeypatch) -> None:
    g = _make_repo(tmp_path)
    sample = tmp_path / "tools" / "safe.txt"
    sample.parent.mkdir(parents=True, exist_ok=True)
    sample.write_text("ok", encoding="utf-8")
    monkeypatch.setattr(guardian_mod, "SECRET_REGEXES", [re.compile(r"DUMMY_SECRET")])
    monkeypatch.setattr(guardian_mod, "DIFF_RISK_REGEXES", [re.compile(r"DUMMY_SECRET")])

    def fake_git(*parts: str, check: bool = False) -> CmdResult:
        if parts[:3] == ("diff", "--staged", "--"):
            return CmdResult(True, "+Authorization: DUMMY_SECRET", "", 0)
        return CmdResult(True, "", "", 0)

    monkeypatch.setattr(g, "_git", fake_git)
    out = g._post_stage_findings(["tools/safe.txt"])
    assert out["staged_secret_findings"], "staged diff must be scanned for risky patterns"


def test_unstage_files_is_targeted_not_global(tmp_path: Path, monkeypatch) -> None:
    g = _make_repo(tmp_path)
    calls: list[tuple[str, ...]] = []

    def fake_git(*parts: str, check: bool = False) -> CmdResult:
        calls.append(parts)
        return CmdResult(True, "", "", 0)

    monkeypatch.setattr(g, "_git", fake_git)
    g._unstage_files(["docs/a.md", "tools/b.py"])
    assert calls == [
        ("restore", "--staged", "--", "docs/a.md"),
        ("restore", "--staged", "--", "tools/b.py"),
    ]
