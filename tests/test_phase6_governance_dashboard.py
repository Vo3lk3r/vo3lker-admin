from __future__ import annotations

import json
from pathlib import Path

from tools import phase6_governance_dashboard


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _seed_repo(root: Path, *, p4_status: str = "pass") -> None:
    _write(
        root / "reports/phase4/kpi_dashboard_latest.json",
        {"overall_status": p4_status, "generated_at_utc": "2026-03-01T00:00:00Z"},
    )
    _write(
        root / "docs/runbooks/PHASE5_EVAL_PASSRATE_SNAPSHOT_2026-03-01.json",
        {"status": "PASS", "meets_threshold": True, "pass_rate_percent": 100.0, "min_pass_rate_percent": 80.0},
    )
    _write(
        root / "docs/runbooks/PHASE5_MULTICONTAINER_TRACE_SNAPSHOT_2026-03-01.json",
        {"status": "pass", "services": ["a", "b"]},
    )
    _write(
        root / "docs/runbooks/PHASE5_CHAOS_RESILIENCE_SNAPSHOT_2026-03-01.json",
        {"status": "PASS", "scenario_count": 3, "fail_count": 0},
    )
    _write(
        root / "docs/runbooks/PHASE5_AGENT_PERFORMANCE_BUDGET_SNAPSHOT_2026-03-01.json",
        {"status": "PASS", "violation_count": 0},
    )
    _write(
        root / "docs/runbooks/PHASE5_READINESS_GATE_SNAPSHOT_2026-03-01.json",
        {"status": "PASS", "fail_count": 0, "check_count": 12},
    )
    _write(
        root / "docs/runbooks/PHASE6_KPI_FRAMEWORK_SNAPSHOT_2026-03-01.json",
        {"status": "baseline", "framework_version": "phase6_kpi_v1", "kpis": [1, 2, 3, 4]},
    )
    _write(
        root / "docs/runbooks/PHASE6_RUNTIME_RESILIENCE_REPORT_2026-03-01.json",
        {"status": "PASS", "fail_count": 0},
    )
    _write(
        root / "docs/runbooks/PHASE6_SHARED_STATE_V2_CHECK_REPORT_2026-03-01.json",
        {"valid": True, "errors": []},
    )
    _write(
        root / "docs/runbooks/PHASE6_EVAL_PROFILE_IMPACT_REPORT_2026-03-01.json",
        {"valid": True, "errors": []},
    )


def test_governance_dashboard_partial_when_phase4_partial(tmp_path: Path) -> None:
    _seed_repo(tmp_path, p4_status="partial")
    out_json = tmp_path / "out" / "dashboard.json"
    out_md = tmp_path / "out" / "dashboard.md"

    code = phase6_governance_dashboard.main(
        ["--repo-root", str(tmp_path), "--out-json", str(out_json), "--out-md", str(out_md)]
    )
    assert code == 0
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["overall_status"] == "partial"
    assert report["phases"]["phase4"]["status"] == "partial"
    assert report["phases"]["phase5"]["status"] == "pass"
    assert report["phases"]["phase6"]["status"] == "pass"


def test_governance_dashboard_strict_fails_on_missing_inputs(tmp_path: Path) -> None:
    # Seed only one file to force unknown statuses.
    _write(
        tmp_path / "reports/phase4/kpi_dashboard_latest.json",
        {"overall_status": "pass", "generated_at_utc": "2026-03-01T00:00:00Z"},
    )
    out_json = tmp_path / "out" / "dashboard.json"
    out_md = tmp_path / "out" / "dashboard.md"

    code = phase6_governance_dashboard.main(
        [
            "--repo-root",
            str(tmp_path),
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
            "--strict",
        ]
    )
    assert code == 10
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["overall_status"] in {"partial", "fail"}
