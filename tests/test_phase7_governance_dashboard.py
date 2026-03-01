from __future__ import annotations

import json
from pathlib import Path

from tools import phase7_governance_dashboard


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _seed(root: Path, *, bad_delta: bool = False) -> None:
    _write(root / "docs/runbooks/PHASE6_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json", {"overall_status": "partial"})
    _write(
        root / "docs/runbooks/PHASE6_KPI_FRAMEWORK_SNAPSHOT_2026-03-01.json",
        {
            "kpis": [
                {"name": "reliability_success_rate", "target": 0.98},
                {"name": "throughput_daily_verifies", "target": 20},
                {"name": "mttr_minutes", "target_max": 30},
            ]
        },
    )
    _write(
        root / "docs/runbooks/PHASE7_KPI_TARGETS_SNAPSHOT_2026-03-01.json",
        {
            "framework_version": "phase7_kpi_v1",
            "kpis": [
                {"name": "reliability_success_rate", "target": 0.985 if not bad_delta else 0.97},
                {"name": "throughput_daily_verifies", "target": 22},
                {"name": "mttr_minutes", "target_max": 27},
            ],
        },
    )
    _write(root / "docs/runbooks/PHASE7_ENTRY_GATE_SNAPSHOT_2026-03-01.json", {"overall_decision": "GO"})
    _write(root / "docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json", {"status": "warn", "warn_count": 1, "critical_count": 0})


def test_phase7_dashboard_builds_with_phase7_signals(tmp_path: Path) -> None:
    _seed(tmp_path, bad_delta=False)
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"
    code = phase7_governance_dashboard.main(
        ["--repo-root", str(tmp_path), "--out-json", str(out_json), "--out-md", str(out_md)]
    )
    assert code == 0
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["phases"]["phase7"]["status"] in {"pass", "partial"}
    assert "kpi_delta_vs_phase6" in report["phases"]["phase7"]["signals"]


def test_phase7_dashboard_strict_fails_on_negative_delta(tmp_path: Path) -> None:
    _seed(tmp_path, bad_delta=True)
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"
    code = phase7_governance_dashboard.main(
        ["--repo-root", str(tmp_path), "--out-json", str(out_json), "--out-md", str(out_md), "--strict"]
    )
    assert code == 10
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["phases"]["phase7"]["signals"]["kpi_delta_vs_phase6"]["status"] == "fail"
