from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_baseline_runner_smoke(tmp_path: Path):
    scenarios = tmp_path / "scenarios.jsonl"
    scenarios.write_text(
        '{"id":"core_001","category":"happy_path","input":{"prompt":"hello"}}\n'
        '{"id":"core_002","category":"edge_case","input":{"prompt":"world"}}\n',
        encoding="utf-8",
    )

    out_dir = tmp_path / "eval_out"
    cmd = [
        sys.executable,
        "-m",
        "eval.run_baseline",
        "--scenarios",
        str(scenarios),
        "--out",
        str(out_dir),
        "--threshold",
        "0.0",
    ]
    cp = subprocess.run(cmd, capture_output=True, text=True)
    assert cp.returncode == 0

    results = json.loads((out_dir / "baseline_results.json").read_text(encoding="utf-8"))
    assert results["total"] == 2
    assert (out_dir / "baseline_summary.md").exists()
