from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from tools import phase16_exit_phase17_entry_gate


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _new_test_root() -> Path:
    root = Path('.pytest_tmp_p1510_cases') / f"case_{uuid.uuid4().hex}"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _seed_required_files(root: Path) -> None:
    for _, rel in phase16_exit_phase17_entry_gate._criteria_paths():
        _write_text(root / rel, "ok")


def test_phase16_entry_gate_go() -> None:
    root = _new_test_root()
    try:
        _seed_required_files(root)
        _write_text(root / "governance/decisions.jsonl", json.dumps({"id": "DEC-2026-03-07-137"}) + "\n")
        _write_text(
            root / "docs/runbooks/PHASE16_RISK_REGISTER_2026-03-07.md",
            "| R1 | some risk | `x` | Medium | Medium | MED | m | o | 2026-04-20 | Open |\n",
        )
        _write_json(
            root / "docs/runbooks/PHASE16_MIDTERM_READINESS_REVIEW_2026-03-07.json",
            {"overall_decision": "GO_WITH_RISKS"},
        )

        out_json = root / "gate.json"
        out_md = root / "gate.md"
        code = phase16_exit_phase17_entry_gate.main(
            [
                "--repo-root", str(root),
                "--out-json", str(out_json),
                "--out-md", str(out_md),
                "--strict",
            ]
        )
        assert code == 0
        report = json.loads(out_json.read_text(encoding="utf-8"))
        assert report["overall_decision"] == "GO"
        assert report["blocking_fail_count"] == 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_phase16_entry_gate_no_go_on_open_high_risk() -> None:
    root = _new_test_root()
    try:
        _seed_required_files(root)
        _write_text(root / "governance/decisions.jsonl", json.dumps({"id": "DEC-2026-03-07-137"}) + "\n")
        _write_text(
            root / "docs/runbooks/PHASE16_RISK_REGISTER_2026-03-07.md",
            "| R-HIGH | severe risk | `x` | High | High | HIGH | m | o | 2026-03-10 | Open |\n",
        )
        _write_json(
            root / "docs/runbooks/PHASE16_MIDTERM_READINESS_REVIEW_2026-03-07.json",
            {"overall_decision": "GO_WITH_RISKS"},
        )

        out_json = root / "gate.json"
        out_md = root / "gate.md"
        code = phase16_exit_phase17_entry_gate.main(
            [
                "--repo-root", str(root),
                "--out-json", str(out_json),
                "--out-md", str(out_md),
                "--strict",
            ]
        )
        assert code == 10
        report = json.loads(out_json.read_text(encoding="utf-8"))
        assert report["overall_decision"] == "NO_GO"
        assert report["blocking_fail_count"] >= 1
    finally:
        shutil.rmtree(root, ignore_errors=True)
