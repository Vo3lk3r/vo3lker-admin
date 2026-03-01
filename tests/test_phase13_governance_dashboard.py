from __future__ import annotations

import json
from pathlib import Path

from tools import phase13_governance_dashboard


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _seed(root: Path, *, bad_delta: bool = False) -> None:
    _write(root / "docs/runbooks/PHASE12_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json", {"overall_status": "partial"})
    _write(
        root / "docs/runbooks/PHASE12_KPI_TARGETS_SNAPSHOT_2026-03-01.json",
        {
            "framework_version": "phase12_kpi_v1",
            "kpis": [
                {"name": "reliability_success_rate", "target": 0.996},
                {"name": "throughput_daily_verifies", "target": 27},
                {"name": "mttr_minutes", "target_max": 19},
            ],
        },
    )
    _write(
        root / "docs/runbooks/PHASE13_KPI_TARGETS_SNAPSHOT_2026-03-01.json",
        {
            "framework_version": "phase13_kpi_v1",
            "kpis": [
                {"name": "reliability_success_rate", "target": 0.997 if not bad_delta else 0.995},
                {"name": "throughput_daily_verifies", "target": 28},
                {"name": "mttr_minutes", "target_max": 18},
            ],
        },
    )
    _write(root / "docs/runbooks/PHASE13_ENTRY_GATE_SNAPSHOT_2026-03-01.json", {"overall_decision": "GO"})
    _write(
        root / "docs/runbooks/PHASE12_MIDTERM_READINESS_REVIEW_2026-03-01.json",
        {"overall_decision": "GO_WITH_RISKS", "risk_count": 2, "blocking_fail_count": 0},
    )


def test_phase13_dashboard_builds_with_phase13_signals(tmp_path: Path) -> None:
    _seed(tmp_path, bad_delta=False)
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"
    code = phase13_governance_dashboard.main(
        ["--repo-root", str(tmp_path), "--out-json", str(out_json), "--out-md", str(out_md)]
    )
    assert code == 0
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["phases"]["phase13"]["status"] in {"pass", "partial"}
    assert "kpi_delta_vs_phase12" in report["phases"]["phase13"]["signals"]


def test_phase13_dashboard_strict_fails_on_negative_delta(tmp_path: Path) -> None:
    _seed(tmp_path, bad_delta=True)
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"
    code = phase13_governance_dashboard.main(
        ["--repo-root", str(tmp_path), "--out-json", str(out_json), "--out-md", str(out_md), "--strict"]
    )
    assert code == 10
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["phases"]["phase13"]["signals"]["kpi_delta_vs_phase12"]["status"] == "fail"


