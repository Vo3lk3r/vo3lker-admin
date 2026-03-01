from __future__ import annotations

import json
from pathlib import Path

from tools import phase14_exit_phase15_entry_gate


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _seed_required_files(root: Path) -> None:
    for _, rel in phase14_exit_phase15_entry_gate._criteria_paths():
        _write_text(root / rel, "ok")


def test_phase14_entry_gate_go(tmp_path: Path) -> None:
    _seed_required_files(tmp_path)
    _write_text(tmp_path / "governance/decisions.jsonl", json.dumps({"id": "DEC-2026-03-01-116"}) + "\n")
    _write_text(
        tmp_path / "docs/runbooks/PHASE14_RISK_REGISTER_2026-03-01.md",
        "| R1 | some risk | `x` | Medium | Medium | MED | m | o | 2026-03-20 | Open |\n",
    )
    _write_json(
        tmp_path / "docs/runbooks/PHASE14_MIDTERM_READINESS_REVIEW_2026-03-01.json",
        {"overall_decision": "GO_WITH_RISKS"},
    )

    out_json = tmp_path / "gate.json"
    out_md = tmp_path / "gate.md"
    code = phase14_exit_phase15_entry_gate.main(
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
    assert code == 0
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["overall_decision"] == "GO"
    assert report["blocking_fail_count"] == 0


def test_phase14_entry_gate_no_go_on_open_high_risk(tmp_path: Path) -> None:
    _seed_required_files(tmp_path)
    _write_text(tmp_path / "governance/decisions.jsonl", json.dumps({"id": "DEC-2026-03-01-116"}) + "\n")
    _write_text(
        tmp_path / "docs/runbooks/PHASE14_RISK_REGISTER_2026-03-01.md",
        "| R-HIGH | severe risk | `x` | High | High | HIGH | m | o | 2026-03-10 | Open |\n",
    )
    _write_json(
        tmp_path / "docs/runbooks/PHASE14_MIDTERM_READINESS_REVIEW_2026-03-01.json",
        {"overall_decision": "GO_WITH_RISKS"},
    )

    out_json = tmp_path / "gate.json"
    out_md = tmp_path / "gate.md"
    code = phase14_exit_phase15_entry_gate.main(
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
    assert report["overall_decision"] == "NO_GO"
    assert report["blocking_fail_count"] >= 1



