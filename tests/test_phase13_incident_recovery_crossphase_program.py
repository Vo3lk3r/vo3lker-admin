from __future__ import annotations

import json
from pathlib import Path

from tools import phase13_incident_recovery_crossphase_program as monthly


def test_phase13_crossphase_program_selects_deterministic_scenario(tmp_path: Path) -> None:
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"
    rc = monthly.main(
        [
            "--today",
            "2026-03-01",
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
        ]
    )
    assert rc == 0
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["status"] == "PASS"
    assert report["scenario"]["id"] == "SCN-P13-CROSSPHASE-GATE-ROLLBACK"


def test_phase13_crossphase_program_strict_fails_on_injected_step_failure(tmp_path: Path) -> None:
    out_json = tmp_path / "out.json"
    out_md = tmp_path / "out.md"
    rc = monthly.main(
        [
            "--today",
            "2026-03-01",
            "--inject-failure",
            "recovery_step_01",
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
            "--strict",
        ]
    )
    assert rc == 10
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["status"] == "FAIL"
    assert report["fail_count"] == 1


def test_phase13_crossphase_program_invalid_scenario_returns_error() -> None:
    rc = monthly.main(["--scenario-id", "NOPE-123"])
    assert rc == 2


