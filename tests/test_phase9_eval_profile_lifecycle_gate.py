from __future__ import annotations

import json
import os
from pathlib import Path

from tools import phase9_eval_profile_lifecycle_gate as gate


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _policy() -> dict:
    return {
        "schema_version": "1.0",
        "require_registry_update_on_profile_change": True,
        "allowed_states": ["experimental", "stable", "deprecated", "archived"],
        "require_decision_id_for_promotions": True,
        "require_decision_id_for_deprecations": True,
        "require_decision_id_for_archives": True,
        "require_archive_reason": True,
        "require_archive_after_sunset": True,
        "max_sunset_window_days": 120,
        "archive_grace_days": 30,
        "require_exit_candidates": True,
        "require_exit_candidate_owner": True,
        "require_exit_candidate_evidence": True,
        "exit_candidate_allowed_states": ["stable"],
        "exit_candidate_allowed_readiness": ["ready", "monitor", "blocked"],
        "require_decision_id_for_ready_exit_candidates": True,
    }


def test_phase9_lifecycle_gate_pass_on_valid_registry(tmp_path: Path) -> None:
    cur = tmp_path / "cur"
    rel_registry = Path("eval/profiles/phase9_lifecycle_registry.json")
    rel_policy = Path("config/phase9_eval_profile_lifecycle_policy.json")
    _write(
        cur / rel_registry,
        {
            "schema_version": "1.0",
            "active_profiles": [
                {
                    "name": "release_readiness_v1",
                    "state": "stable",
                    "exit_candidate": True,
                    "exit_owner": "Owner Governance",
                    "exit_readiness": "ready",
                    "exit_decision_id": "DEC-2026-03-01-001",
                    "exit_evidence_path": "docs/runbooks/PHASE9_KPI_TARGETS_SNAPSHOT_2026-03-01.json",
                }
            ],
            "promotions": [],
            "deprecations": [],
            "archives": [],
        },
    )
    _write(cur / rel_policy, _policy())
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"

    cwd = Path.cwd()
    try:
        os.chdir(cur)
        rc = gate.main(
            [
                "--changed-files",
                "/dev/null",
                "--policy-path",
                str(cur / rel_policy),
                "--registry-path",
                str(cur / rel_registry),
                "--out-json",
                str(out_json),
                "--out-md",
                str(out_md),
                "--strict",
            ]
        )
    finally:
        os.chdir(cwd)

    assert rc == 0
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["valid"] is True


def test_phase9_lifecycle_gate_fails_without_exit_candidates(tmp_path: Path) -> None:
    cur = tmp_path / "cur"
    rel_registry = Path("eval/profiles/phase9_lifecycle_registry.json")
    rel_policy = Path("config/phase9_eval_profile_lifecycle_policy.json")
    _write(
        cur / rel_registry,
        {
            "schema_version": "1.0",
            "active_profiles": [{"name": "release_readiness_v1", "state": "stable"}],
            "promotions": [],
            "deprecations": [],
            "archives": [],
        },
    )
    _write(cur / rel_policy, _policy())
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"

    cwd = Path.cwd()
    try:
        os.chdir(cur)
        rc = gate.main(
            [
                "--changed-files",
                "/dev/null",
                "--policy-path",
                str(cur / rel_policy),
                "--registry-path",
                str(cur / rel_registry),
                "--out-json",
                str(out_json),
                "--out-md",
                str(out_md),
                "--strict",
            ]
        )
    finally:
        os.chdir(cwd)

    assert rc == 10
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert any(f["code"] == "missing_exit_candidates" for f in report["findings"])


def test_phase9_lifecycle_gate_fails_ready_exit_without_decision(tmp_path: Path) -> None:
    cur = tmp_path / "cur"
    rel_registry = Path("eval/profiles/phase9_lifecycle_registry.json")
    rel_policy = Path("config/phase9_eval_profile_lifecycle_policy.json")
    _write(
        cur / rel_registry,
        {
            "schema_version": "1.0",
            "active_profiles": [
                {
                    "name": "release_readiness_v1",
                    "state": "stable",
                    "exit_candidate": True,
                    "exit_owner": "Owner Governance",
                    "exit_readiness": "ready",
                    "exit_evidence_path": "docs/runbooks/PHASE9_KPI_TARGETS_SNAPSHOT_2026-03-01.json",
                    "exit_decision_id": "",
                }
            ],
            "promotions": [],
            "deprecations": [],
            "archives": [],
        },
    )
    _write(cur / rel_policy, _policy())
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"

    cwd = Path.cwd()
    try:
        os.chdir(cur)
        rc = gate.main(
            [
                "--changed-files",
                "/dev/null",
                "--policy-path",
                str(cur / rel_policy),
                "--registry-path",
                str(cur / rel_registry),
                "--out-json",
                str(out_json),
                "--out-md",
                str(out_md),
                "--strict",
            ]
        )
    finally:
        os.chdir(cwd)

    assert rc == 10
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert any(f["code"] == "missing_ready_exit_decision_id" for f in report["findings"])
