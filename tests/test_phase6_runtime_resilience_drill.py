from __future__ import annotations

import json
from pathlib import Path

from tools import phase6_runtime_resilience_drill


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_runtime_resilience_drill_pass_strict(tmp_path: Path) -> None:
    out_json = tmp_path / "drill.json"
    out_md = tmp_path / "drill.md"
    exit_code = phase6_runtime_resilience_drill.main(
        [
            "--work-dir",
            str(tmp_path / "work"),
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
            "--strict",
        ]
    )
    assert exit_code == 0

    result = _read_json(out_json)
    assert result["status"] == "PASS"
    assert result["fail_count"] == 0
    assert any(s["step"] == "recover_from_backup" and s["status"] == "ok" for s in result["steps"])
    assert any(s["step"] == "verify_recovered_state" and s["status"] == "ok" for s in result["steps"])


def test_runtime_resilience_drill_injected_failure_fails_strict(tmp_path: Path) -> None:
    out_json = tmp_path / "drill_fail.json"
    out_md = tmp_path / "drill_fail.md"
    exit_code = phase6_runtime_resilience_drill.main(
        [
            "--work-dir",
            str(tmp_path / "work"),
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
            "--inject-failure",
            "recover",
            "--strict",
        ]
    )
    assert exit_code == 10

    result = _read_json(out_json)
    assert result["status"] == "FAIL"
    assert result["fail_count"] >= 1
    assert any(s["step"] == "recover_from_backup" and s["status"] == "fail" for s in result["steps"])
