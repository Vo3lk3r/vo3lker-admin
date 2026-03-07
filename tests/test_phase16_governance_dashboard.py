from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from tools import phase16_governance_dashboard


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _seed(root: Path, *, bad_delta: bool = False) -> None:
    _write(root / "docs/runbooks/PHASE15_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-07.json", {"overall_status": "partial"})
    _write(
        root / "docs/runbooks/PHASE15_KPI_TARGETS_SNAPSHOT_2026-03-07.json",
        {
            "framework_version": "phase16_kpi_v1",
            "kpis": [
                {"name": "reliability_success_rate", "target": 0.997},
                {"name": "throughput_daily_verifies", "target": 28},
                {"name": "mttr_minutes", "target_max": 18},
            ],
        },
    )
    _write(
        root / "docs/runbooks/PHASE16_KPI_TARGETS_SNAPSHOT_2026-03-07.json",
        {
            "framework_version": "phase16_kpi_v1",
            "kpis": [
                {"name": "reliability_success_rate", "target": 0.998 if not bad_delta else 0.996},
                {"name": "throughput_daily_verifies", "target": 29},
                {"name": "mttr_minutes", "target_max": 17},
            ],
        },
    )
    _write(root / "docs/runbooks/PHASE16_ENTRY_GATE_SNAPSHOT_2026-03-07.json", {"overall_decision": "GO"})
    _write(
        root / "docs/runbooks/PHASE15_MIDTERM_READINESS_REVIEW_2026-03-07.json",
        {"overall_decision": "GO_WITH_RISKS", "risk_count": 2, "blocking_fail_count": 0},
    )


def _new_test_root() -> Path:
    root = Path(".pytest_tmp_p1503_cases") / f"case_{uuid.uuid4().hex}"
    root.mkdir(parents=True, exist_ok=True)
    return root


def test_phase16_dashboard_builds_with_phase16_signals() -> None:
    root = _new_test_root()
    try:
        _seed(root, bad_delta=False)
        out_json = root / "out.json"
        out_md = root / "out.md"
        code = phase16_governance_dashboard.main(
            ["--repo-root", str(root), "--out-json", str(out_json), "--out-md", str(out_md)]
        )
        assert code == 0
        report = json.loads(out_json.read_text(encoding="utf-8"))
        assert report["phases"]["phase16"]["status"] in {"pass", "partial"}
        assert "kpi_delta_vs_phase15" in report["phases"]["phase16"]["signals"]
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_phase16_dashboard_strict_fails_on_negative_delta() -> None:
    root = _new_test_root()
    try:
        _seed(root, bad_delta=True)
        out_json = root / "out.json"
        out_md = root / "out.md"
        code = phase16_governance_dashboard.main(
            ["--repo-root", str(root), "--out-json", str(out_json), "--out-md", str(out_md), "--strict"]
        )
        assert code == 10
        report = json.loads(out_json.read_text(encoding="utf-8"))
        assert report["phases"]["phase16"]["signals"]["kpi_delta_vs_phase15"]["status"] == "fail"
    finally:
        shutil.rmtree(root, ignore_errors=True)

