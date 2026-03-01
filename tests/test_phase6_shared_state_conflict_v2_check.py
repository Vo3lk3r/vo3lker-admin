from __future__ import annotations

import json
from pathlib import Path

from tools import phase6_shared_state_conflict_v2_check


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_shared_state_v2_validator_pass(tmp_path: Path) -> None:
    payload = {
        "schema_version": "2.0",
        "state_version": 3,
        "state": {"compliance": {"status": "success"}},
        "conflict_resolution": {
            "policy": "last_writer_wins",
            "conflicts": [
                {
                    "key": "compliance.status",
                    "winner": "compliance_agent",
                    "loser": "autopilot_agent",
                    "reason": "newer timestamp",
                    "resolved_at_utc": "2026-03-01T00:00:00Z",
                }
            ],
            "resolved_count": 1,
        },
    }
    input_path = tmp_path / "shared_state.json"
    normalized_out = tmp_path / "normalized.json"
    report_out = tmp_path / "report.json"
    _write(input_path, payload)

    exit_code = phase6_shared_state_conflict_v2_check.main(
        [
            "--input",
            str(input_path),
            "--normalized-out",
            str(normalized_out),
            "--report-out",
            str(report_out),
        ]
    )
    assert exit_code == 0
    report = _read(report_out)
    assert report["valid"] is True


def test_shared_state_v2_validator_fail_on_bad_conflict_count(tmp_path: Path) -> None:
    payload = {
        "schema_version": "2.0",
        "state_version": 3,
        "state": {"compliance": {"status": "success"}},
        "conflict_resolution": {
            "policy": "last_writer_wins",
            "conflicts": [],
            "resolved_count": 2,
        },
    }
    input_path = tmp_path / "shared_state.json"
    normalized_out = tmp_path / "normalized.json"
    report_out = tmp_path / "report.json"
    _write(input_path, payload)

    exit_code = phase6_shared_state_conflict_v2_check.main(
        [
            "--input",
            str(input_path),
            "--normalized-out",
            str(normalized_out),
            "--report-out",
            str(report_out),
        ]
    )
    assert exit_code == 10
    report = _read(report_out)
    assert report["valid"] is False
    assert any("resolved_count" in err for err in report["errors"])
