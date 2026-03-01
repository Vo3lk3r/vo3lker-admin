from __future__ import annotations

import json
import os
from pathlib import Path

from tools import phase7_eval_profile_lifecycle_gate as gate


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _policy() -> dict:
    return {
        "schema_version": "1.0",
        "require_registry_update_on_profile_change": True,
        "allowed_states": ["experimental", "stable", "deprecated"],
        "require_decision_id_for_promotions": True,
        "require_decision_id_for_deprecations": True,
        "max_deprecation_window_days": 120,
    }


def test_lifecycle_gate_pass_when_registry_and_profile_change_are_aligned(tmp_path: Path) -> None:
    base = tmp_path / "base"
    cur = tmp_path / "cur"
    rel_profile = Path("eval/profiles/compliance_gate_v1.json")
    rel_registry = Path("eval/profiles/lifecycle_registry.json")
    rel_policy = Path("config/eval_profile_lifecycle_policy.json")

    _write(base / rel_profile, {"name": "compliance_gate_v1", "include_evaluators": ["data_integrity"]})
    _write(cur / rel_profile, {"name": "compliance_gate_v2", "include_evaluators": ["data_integrity", "completion_rate"]})

    _write(
        base / rel_registry,
        {
            "schema_version": "1.0",
            "active_profiles": [{"name": "compliance_gate_v1", "state": "stable"}],
            "promotions": [],
            "deprecations": [],
        },
    )
    _write(
        cur / rel_registry,
        {
            "schema_version": "1.0",
            "active_profiles": [{"name": "compliance_gate_v1", "state": "stable"}],
            "promotions": [
                {
                    "name": "compliance_gate_v1",
                    "from": "experimental",
                    "to": "stable",
                    "date": "2026-03-01",
                    "decision_id": "DEC-2026-03-01-001",
                }
            ],
            "deprecations": [],
        },
    )
    _write(cur / rel_policy, _policy())
    changed = tmp_path / "changed.txt"
    changed.write_text("eval/profiles/compliance_gate_v1.json\neval/profiles/lifecycle_registry.json\n", encoding="utf-8")
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"

    cwd = Path.cwd()
    try:
        os.chdir(cur)
        code = gate.main(
            [
                "--changed-files",
                str(changed),
                "--base-profiles-dir",
                str(base),
                "--base-registry-path",
                str(base / rel_registry),
                "--policy-path",
                str(cur / rel_policy),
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
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["valid"] is True


def test_lifecycle_gate_fails_when_profile_changes_without_registry_update(tmp_path: Path) -> None:
    cur = tmp_path / "cur"
    rel_profile = Path("eval/profiles/compliance_gate_v1.json")
    rel_registry = Path("eval/profiles/lifecycle_registry.json")
    rel_policy = Path("config/eval_profile_lifecycle_policy.json")

    _write(cur / rel_profile, {"name": "compliance_gate_v1", "include_evaluators": ["data_integrity"]})
    _write(
        cur / rel_registry,
        {
            "schema_version": "1.0",
            "active_profiles": [{"name": "compliance_gate_v1", "state": "stable"}],
            "promotions": [],
            "deprecations": [],
        },
    )
    _write(cur / rel_policy, _policy())
    changed = tmp_path / "changed.txt"
    changed.write_text("eval/profiles/compliance_gate_v1.json\n", encoding="utf-8")
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"

    cwd = Path.cwd()
    try:
        os.chdir(cur)
        code = gate.main(
            [
                "--changed-files",
                str(changed),
                "--policy-path",
                str(cur / rel_policy),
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
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert any(f["code"] == "registry_not_updated" for f in report["findings"])


def test_lifecycle_gate_fails_on_invalid_deprecation_window(tmp_path: Path) -> None:
    base = tmp_path / "base"
    cur = tmp_path / "cur"
    rel_registry = Path("eval/profiles/lifecycle_registry.json")
    rel_policy = Path("config/eval_profile_lifecycle_policy.json")

    _write(
        base / rel_registry,
        {"schema_version": "1.0", "active_profiles": [], "promotions": [], "deprecations": []},
    )
    _write(
        cur / rel_registry,
        {
            "schema_version": "1.0",
            "active_profiles": [],
            "promotions": [],
            "deprecations": [
                {
                    "name": "legacy_profile_v1",
                    "replacement": "new_profile_v2",
                    "sunset_date": "2027-12-31",
                    "decision_id": "DEC-2026-03-01-002",
                }
            ],
        },
    )
    _write(cur / rel_policy, _policy())
    changed = tmp_path / "changed.txt"
    changed.write_text("eval/profiles/lifecycle_registry.json\n", encoding="utf-8")
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"

    cwd = Path.cwd()
    try:
        os.chdir(cur)
        code = gate.main(
            [
                "--changed-files",
                str(changed),
                "--base-registry-path",
                str(base / rel_registry),
                "--policy-path",
                str(cur / rel_policy),
                "--today",
                "2026-03-01",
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
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert any(f["code"] == "invalid_sunset_window" for f in report["findings"])
