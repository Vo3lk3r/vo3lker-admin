"""Tests for secret_tower scanner and healthchecks changes (GitHub token support)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Ensure secret_tower src is importable
_TOWER = Path(__file__).resolve().parents[2] / "tools" / "secret_tower"
if str(_TOWER) not in sys.path:
    sys.path.insert(0, str(_TOWER))

from src.scanner import RULES, scan_paths  # noqa: E402
from src.healthchecks import _check_github, run_health_checks, _shape_ok  # noqa: E402


# ---------------------------------------------------------------------------
# scanner – GitHub PAT rules
# ---------------------------------------------------------------------------

def _rule_names() -> list[str]:
    return [r.name for r in RULES]


def test_github_classic_pat_rule_present() -> None:
    assert "GitHub Personal Access Token (Classic)" in _rule_names()


def test_github_finegrained_pat_rule_present() -> None:
    assert "GitHub Fine-Grained Personal Access Token" in _rule_names()


def test_github_classic_pat_regex_matches() -> None:
    rule = next(r for r in RULES if r.name == "GitHub Personal Access Token (Classic)")
    sample = "ghp_" + "A" * 36
    assert rule.regex.search(sample) is not None


def test_github_classic_pat_regex_no_false_positive_short() -> None:
    rule = next(r for r in RULES if r.name == "GitHub Personal Access Token (Classic)")
    # Too short — should NOT match
    assert rule.regex.search("ghp_short") is None


def test_github_finegrained_pat_regex_matches() -> None:
    rule = next(r for r in RULES if r.name == "GitHub Fine-Grained Personal Access Token")
    sample = "github_pat_" + "B" * 20
    assert rule.regex.search(sample) is not None


def test_github_finegrained_pat_risk_is_high() -> None:
    rule = next(r for r in RULES if r.name == "GitHub Fine-Grained Personal Access Token")
    assert rule.risk == "high"


def test_github_classic_pat_risk_is_high() -> None:
    rule = next(r for r in RULES if r.name == "GitHub Personal Access Token (Classic)")
    assert rule.risk == "high"


def test_scan_detects_github_classic_pat(tmp_path: Path) -> None:
    sample = "ghp_" + "X" * 40
    (tmp_path / "config.txt").write_text(f"token = {sample}\n", encoding="utf-8")
    findings = scan_paths(repo_root=str(tmp_path))
    assert any(f["service_guess"] == "github" for f in findings), "github PAT not detected"


def test_scan_detects_github_finegrained_pat(tmp_path: Path) -> None:
    sample = "github_pat_" + "Y" * 30
    (tmp_path / "settings.env").write_text(f"GH_TOKEN={sample}\n", encoding="utf-8")
    findings = scan_paths(repo_root=str(tmp_path))
    assert any(f["service_guess"] == "github" for f in findings), "fine-grained PAT not detected"


# ---------------------------------------------------------------------------
# healthchecks – GITHUB_TOKEN shape validation
# ---------------------------------------------------------------------------

def test_shape_ok_github_classic_pat() -> None:
    token = "ghp_" + "A" * 40
    assert _shape_ok("GITHUB_TOKEN", token) is True


def test_shape_ok_github_finegrained_pat() -> None:
    token = "github_pat_" + "B" * 30
    assert _shape_ok("GITHUB_TOKEN", token) is True


def test_shape_ok_github_legacy_40char() -> None:
    token = "a" * 40  # 40 hex chars (a-f are valid hex)
    assert _shape_ok("GITHUB_TOKEN", token) is True


def test_shape_ok_github_legacy_non_hex_fails() -> None:
    # Uppercase letters are not valid in legacy hex tokens
    token = "A" * 40
    assert _shape_ok("GITHUB_TOKEN", token) is False


def test_shape_ok_github_too_short_fails() -> None:
    assert _shape_ok("GITHUB_TOKEN", "short") is False


def test_check_github_skip_when_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    result = _check_github(network_on=False, dry_run=True)
    assert result["status"] == "skip"
    assert result["name"] == "github"


def test_check_github_ok_dry_run_with_valid_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", "ghp_" + "Z" * 36)
    result = _check_github(network_on=False, dry_run=True)
    assert result["status"] == "ok"
    assert result["network_used"] is False


def test_check_github_warn_invalid_format(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", "bad_format_token")
    result = _check_github(network_on=False, dry_run=True)
    assert result["status"] == "warn"


def test_run_health_checks_includes_github(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    result = run_health_checks(network_mode="off")
    names = [c["name"] for c in result["checks"]]
    assert "github" in names


def test_run_health_checks_total_is_four(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    result = run_health_checks(network_mode="off")
    assert result["summary"]["total"] == 4
