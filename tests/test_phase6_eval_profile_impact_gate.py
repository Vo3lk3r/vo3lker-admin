from __future__ import annotations

import json
import os
from pathlib import Path

from tools import phase6_eval_profile_impact_gate


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_profile_impact_pass_with_version_bump(tmp_path: Path) -> None:
    base_root = tmp_path / "base"
    current_root = tmp_path / "current"
    rel = Path("eval/profiles/compliance_gate_v1.json")

    _write(
        base_root / rel,
        {
            "name": "compliance_gate_v1",
            "include_evaluators": ["data_integrity"],
            "required_status": {"data_integrity": "pass"},
        },
    )
    _write(
        current_root / rel,
        {
            "name": "compliance_gate_v2",
            "include_evaluators": ["data_integrity", "completion_rate"],
            "required_status": {
                "data_integrity": "pass",
                "completion_rate": "pass_or_partial",
            },
        },
    )

    changed = tmp_path / "changed.txt"
    changed.write_text("eval/profiles/compliance_gate_v1.json\n", encoding="utf-8")
    out_json = tmp_path / "report.json"
    out_md = tmp_path / "report.md"

    cwd = Path.cwd()
    try:
        # The tool expects profile paths relative to repository root.
        os.chdir(current_root)
        code = phase6_eval_profile_impact_gate.main(
            [
                "--changed-files",
                str(changed),
                "--base-profiles-dir",
                str(base_root),
                "--out-json",
                str(out_json),
                "--out-md",
                str(out_md),
                "--strict",
            ]
        )
    finally:
        os.chdir(cwd)

    assert code == 0
    report = _read(out_json)
    assert report["valid"] is True
    assert report["profiles_checked"] == 1
    impact = report["impacts"][0]
    assert impact["version_previous"] == 1
    assert impact["version_current"] == 2
    assert impact["version_bumped"] is True


def test_profile_impact_fail_without_version_bump(tmp_path: Path) -> None:
    base_root = tmp_path / "base"
    current_root = tmp_path / "current"
    rel = Path("eval/profiles/release_readiness_v1.json")

    base_payload = {
        "name": "release_readiness_v1",
        "include_evaluators": ["data_integrity"],
        "required_status": {"data_integrity": "pass"},
    }
    current_payload = {
        "name": "release_readiness_v1",
        "include_evaluators": ["data_integrity", "semantic_quality"],
        "required_status": {"data_integrity": "pass", "semantic_quality": "pass_or_partial"},
    }
    _write(base_root / rel, base_payload)
    _write(current_root / rel, current_payload)

    changed = tmp_path / "changed.txt"
    changed.write_text("eval/profiles/release_readiness_v1.json\n", encoding="utf-8")
    out_json = tmp_path / "report.json"
    out_md = tmp_path / "report.md"

    cwd = Path.cwd()
    try:
        os.chdir(current_root)
        code = phase6_eval_profile_impact_gate.main(
            [
                "--changed-files",
                str(changed),
                "--base-profiles-dir",
                str(base_root),
                "--out-json",
                str(out_json),
                "--out-md",
                str(out_md),
                "--strict",
            ]
        )
    finally:
        os.chdir(cwd)

    assert code == 10
    report = _read(out_json)
    assert report["valid"] is False
    assert any("version bump required" in err for err in report["errors"])


def test_profile_impact_pass_when_no_profile_changes(tmp_path: Path) -> None:
    current_root = tmp_path / "current"
    current_root.mkdir(parents=True, exist_ok=True)
    changed = tmp_path / "changed.txt"
    changed.write_text("README.md\nsrc/main.py\n", encoding="utf-8")
    out_json = tmp_path / "report.json"
    out_md = tmp_path / "report.md"

    cwd = Path.cwd()
    try:
        os.chdir(current_root)
        code = phase6_eval_profile_impact_gate.main(
            [
                "--changed-files",
                str(changed),
                "--out-json",
                str(out_json),
                "--out-md",
                str(out_md),
                "--strict",
            ]
        )
    finally:
        os.chdir(cwd)

    assert code == 0
    report = _read(out_json)
    assert report["valid"] is True
    assert report["profiles_checked"] == 0
