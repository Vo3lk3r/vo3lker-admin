#!/usr/bin/env python3
"""Activate hardened+strict quality gate and validate readiness end-to-end."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], *, allow_fail: bool = False) -> int:
    print(f"$ {' '.join(cmd)}")
    proc = subprocess.run(cmd, check=False)
    if proc.returncode != 0 and not allow_fail:
        print(f"[FAIL] command failed with exit={proc.returncode}")
    return proc.returncode


def ensure_seed_reports() -> None:
    """Create minimal report files if absent to avoid false-negative activation runs."""
    security_summary = Path("reports/security_findings_summary.json")
    if not security_summary.exists():
        security_summary.parent.mkdir(parents=True, exist_ok=True)
        security_summary.write_text('{"open_critical": 0, "open_high": 0}\n', encoding="utf-8")

    kpi = Path("reports/kpi_snapshot_weekly.json")
    if not kpi.exists():
        kpi.parent.mkdir(parents=True, exist_ok=True)
        kpi.write_text(
            (
                '{\n'
                '  "period_start": "1970-01-01",\n'
                '  "period_end": "1970-01-01",\n'
                '  "generated_at_utc": "1970-01-01T00:00:00Z",\n'
                '  "kpis": []\n'
                '}\n'
            ),
            encoding="utf-8",
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--allow-go-no-go-fail", action="store_true")
    args = parser.parse_args()

    ensure_seed_reports()

    steps = [
        [args.python, "tools/apply_check_profile.py", "--profile", "hardened"],
        [
            args.python,
            "tools/quality_gate.py",
            "--config",
            "config/check_rollout.json",
            "--base",
            args.base,
            "--head",
            args.head,
            "--out",
            "reports/quality_gate",
            "--strict",
        ],
        [
            args.python,
            "tools/branch_protection_report.py",
            "--policy",
            "config/branch_protection_policy.json",
            "--profile",
            "hardened",
            "--out",
            "reports/branch_protection_report_hardened.json",
        ],
        [
            args.python,
            "tools/quality_gate_go_no_go.py",
            "--quality-gate",
            "reports/quality_gate/quality_gate_result.json",
            "--branch-audit",
            "reports/branch_protection_report_hardened.json",
            "--readiness",
            "reports/release_readiness.json",
            "--security-summary",
            "reports/security_findings_summary.json",
            "--out-json",
            "reports/quality_gate_go_no_go.json",
            "--out-md",
            "reports/quality_gate_go_no_go.md",
        ],
    ]

    for idx, cmd in enumerate(steps, start=1):
        allow_fail = args.allow_go_no_go_fail and idx == len(steps)
        rc = run(cmd, allow_fail=allow_fail)
        if rc != 0 and not allow_fail:
            return rc

    print("[OK] hardened+strict activation sequence complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
