from __future__ import annotations

import json
from pathlib import Path

from tools import phase6_midterm_readiness_review


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_midterm_review_go_with_risks(tmp_path: Path) -> None:
    dashboard = tmp_path / "dashboard.json"
    trend = tmp_path / "trend.json"
    runtime = tmp_path / "runtime.json"
    shared = tmp_path / "shared.json"
    runbook = tmp_path / "runbook.md"
    ledger = tmp_path / "decisions.jsonl"
    out_json = tmp_path / "review.json"
    out_md = tmp_path / "review.md"
    risk_md = tmp_path / "risk.md"

    _write_json(
        dashboard,
        {
            "phases": {
                "phase4": {"status": "partial"},
                "phase5": {"status": "pass"},
                "phase6": {"status": "pass"},
            }
        },
    )
    _write_json(trend, {"status": "warn"})
    _write_json(runtime, {"status": "PASS"})
    _write_json(shared, {"valid": True})
    _write_text(runbook, "ok")
    _write_text(ledger, json.dumps({"id": "DEC-2026-03-01-027"}) + "\n")

    code = phase6_midterm_readiness_review.main(
        [
            "--dashboard-json",
            str(dashboard),
            "--trend-alert-json",
            str(trend),
            "--runtime-json",
            str(runtime),
            "--shared-state-json",
            str(shared),
            "--operator-runbook",
            str(runbook),
            "--decision-ledger",
            str(ledger),
            "--required-decision-id",
            "DEC-2026-03-01-027",
            "--out-review-json",
            str(out_json),
            "--out-review-md",
            str(out_md),
            "--out-risk-md",
            str(risk_md),
            "--strict",
        ]
    )
    assert code == 0
    review = json.loads(out_json.read_text(encoding="utf-8"))
    assert review["overall_decision"] == "GO_WITH_RISKS"
    assert review["risk_count"] >= 1
    assert risk_md.exists()


def test_midterm_review_no_go_on_blocking_fail(tmp_path: Path) -> None:
    dashboard = tmp_path / "dashboard.json"
    trend = tmp_path / "trend.json"
    runtime = tmp_path / "runtime.json"
    shared = tmp_path / "shared.json"
    runbook = tmp_path / "runbook.md"
    ledger = tmp_path / "decisions.jsonl"
    out_json = tmp_path / "review.json"
    out_md = tmp_path / "review.md"
    risk_md = tmp_path / "risk.md"

    _write_json(
        dashboard,
        {
            "phases": {
                "phase4": {"status": "pass"},
                "phase5": {"status": "pass"},
                "phase6": {"status": "fail"},
            }
        },
    )
    _write_json(trend, {"status": "pass"})
    _write_json(runtime, {"status": "FAIL"})
    _write_json(shared, {"valid": False})
    _write_text(runbook, "ok")
    _write_text(ledger, json.dumps({"id": "DEC-2026-03-01-027"}) + "\n")

    code = phase6_midterm_readiness_review.main(
        [
            "--dashboard-json",
            str(dashboard),
            "--trend-alert-json",
            str(trend),
            "--runtime-json",
            str(runtime),
            "--shared-state-json",
            str(shared),
            "--operator-runbook",
            str(runbook),
            "--decision-ledger",
            str(ledger),
            "--required-decision-id",
            "DEC-2026-03-01-027",
            "--out-review-json",
            str(out_json),
            "--out-review-md",
            str(out_md),
            "--out-risk-md",
            str(risk_md),
            "--strict",
        ]
    )
    assert code == 10
    review = json.loads(out_json.read_text(encoding="utf-8"))
    assert review["overall_decision"] == "NO_GO"
    assert review["blocking_fail_count"] >= 1
