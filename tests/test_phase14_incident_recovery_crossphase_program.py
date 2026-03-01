from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from tools import phase14_incident_recovery_crossphase_program as monthly


def _new_test_root() -> Path:
    root = Path(".pytest_tmp_p1405_cases") / f"case_{uuid.uuid4().hex}"
    root.mkdir(parents=True, exist_ok=True)
    return root


def test_phase14_crossphase_program_selects_deterministic_scenario() -> None:
    root = _new_test_root()
    out_json = root / "out.json"
    out_md = root / "out.md"
    try:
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
        assert report["scenario"]["id"] == "SCN-P14-CROSSPHASE-GATE-ROLLBACK"
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_phase14_crossphase_program_strict_fails_on_injected_step_failure() -> None:
    root = _new_test_root()
    out_json = root / "out.json"
    out_md = root / "out.md"
    try:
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
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_phase14_crossphase_program_invalid_scenario_returns_error() -> None:
    rc = monthly.main(["--scenario-id", "NOPE-123"])
    assert rc == 2



