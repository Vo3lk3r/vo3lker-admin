from __future__ import annotations

import json
from pathlib import Path

from src.run_summary import save_run_summary


def test_save_run_summary_normalizes_invalid_inputs(tmp_path: Path):
    out = save_run_summary(
        run_id=" ",
        output_dir=tmp_path,
        exit_code="bad",
        start_time="bad",
        end_time=None,
        modules_executed="not-list",
        input_files=-5,
        processed_files="x",
        config_snapshot="bad",
    )
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["run_id"] == "unknown"
    assert payload["status"] == "FAILURE"
    assert payload["duration_seconds"] == 0.0
    assert payload["metrics"]["modules_executed"] == []
    assert payload["metrics"]["input_files"] == 0
    assert payload["config_snapshot"] == {}


def test_save_run_summary_writes_latest_summary(tmp_path: Path):
    out = save_run_summary(
        run_id="r1",
        output_dir=tmp_path,
        exit_code=0,
        start_time=10.0,
        end_time=12.5,
        modules_executed=["a", ""],
        input_files=1,
        processed_files=1,
        config_snapshot={"k": "v"},
    )
    latest = tmp_path / "latest_summary.json"
    assert out.exists()
    assert latest.exists()
    latest_payload = json.loads(latest.read_text(encoding="utf-8"))
    assert latest_payload["run_id"] == "r1"
    assert latest_payload["status"] == "SUCCESS"
