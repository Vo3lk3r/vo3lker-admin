from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _run_series(tmp_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    cmd = [
        sys.executable,
        "tools/phase4_stability_series.py",
        "--out-dir",
        str(tmp_path),
        "--label",
        "test-series",
        *args,
    ]
    return subprocess.run(cmd, text=True, capture_output=True, check=False)


def test_stability_series_success(tmp_path: Path) -> None:
    proc = _run_series(
        tmp_path,
        "--runs",
        "2",
        "--",
        sys.executable,
        "-c",
        "print('ok')",
    )
    assert proc.returncode == 0, proc.stderr

    summary_files = list(tmp_path.glob("*/summary.json"))
    assert len(summary_files) == 1
    data = json.loads(summary_files[0].read_text(encoding="utf-8"))
    assert data["status"] == "PASS"
    assert data["runs_requested"] == 2
    assert data["runs_executed"] == 2
    assert data["fail_count"] == 0


def test_stability_series_stop_on_failure(tmp_path: Path) -> None:
    proc = _run_series(
        tmp_path,
        "--runs",
        "3",
        "--stop-on-failure",
        "--",
        sys.executable,
        "-c",
        "import sys; sys.exit(1)",
    )
    assert proc.returncode == 1

    summary_files = list(tmp_path.glob("*/summary.json"))
    assert len(summary_files) == 1
    data = json.loads(summary_files[0].read_text(encoding="utf-8"))
    assert data["status"] == "FAIL"
    assert data["runs_executed"] == 1
    assert data["fail_count"] == 1

