from __future__ import annotations

import json
from pathlib import Path

from tools import phase5_chaos_resilience_pack


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_phase5_chaos_resilience_pack_passes_in_strict_mode(tmp_path: Path) -> None:
    out_json = tmp_path / "chaos.json"
    out_md = tmp_path / "chaos.md"
    exit_code = phase5_chaos_resilience_pack.main(
        [
            "--strict",
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
        ]
    )

    assert exit_code == 0
    assert out_json.exists()
    assert out_md.exists()

    data = _read_json(out_json)
    assert data["status"] == "PASS"
    assert data["scenario_count"] == 3
    assert data["fail_count"] == 0


def test_phase5_chaos_resilience_pack_strict_failure_exit(tmp_path: Path) -> None:
    out_json = tmp_path / "chaos_fail.json"
    out_md = tmp_path / "chaos_fail.md"
    exit_code = phase5_chaos_resilience_pack.main(
        [
            "--strict",
            "--inject-failure",
            "upstream_failure_isolation",
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
        ]
    )

    assert exit_code == 10
    data = _read_json(out_json)
    assert data["status"] == "FAIL"
    assert data["fail_count"] == 1
    assert any(s["id"] == "upstream_failure_isolation" and s["status"] == "fail" for s in data["scenarios"])
