#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _safe_label(label: str) -> str:
    return "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in label).strip("_") or "series"


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Run a command N times and generate a stability report."
    )
    p.add_argument("--runs", type=int, default=20, help="Number of runs (default: 20)")
    p.add_argument(
        "--out-dir",
        default="reports/phase4",
        help="Base output directory (default: reports/phase4)",
    )
    p.add_argument("--label", default="multi-agent", help="Report label")
    p.add_argument(
        "--stop-on-failure",
        action="store_true",
        help="Stop series after first failed run",
    )
    p.add_argument(
        "--cwd",
        default=".",
        help="Working directory for command execution (default: .)",
    )
    p.add_argument(
        "--expected-exit-code",
        type=int,
        default=0,
        help="Exit code considered as pass (default: 0)",
    )
    p.add_argument(
        "--min-pass-rate",
        type=float,
        default=100.0,
        help="Minimum pass rate in percent required for PASS status (default: 100.0)",
    )
    p.add_argument(
        "command",
        nargs=argparse.REMAINDER,
        help="Command to execute; use '--' before command",
    )
    args = p.parse_args()

    if args.runs < 1:
        raise SystemExit("--runs must be >= 1")
    if args.min_pass_rate < 0.0 or args.min_pass_rate > 100.0:
        raise SystemExit("--min-pass-rate must be between 0 and 100")
    if not args.command:
        raise SystemExit("Missing command. Example: -- pwsh ./vo3lkr.ps1 verify")
    if args.command[0] == "--":
        args.command = args.command[1:]
    if not args.command:
        raise SystemExit("Missing command after '--'")
    return args


def main() -> int:
    args = parse_args()
    started_utc = _utc_now()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    label = _safe_label(args.label)
    run_dir = Path(args.out_dir) / f"{stamp}__{label}"
    run_dir.mkdir(parents=True, exist_ok=True)

    runs: list[dict[str, object]] = []
    fail_count = 0
    command = args.command

    for idx in range(1, args.runs + 1):
        t0 = time.perf_counter()
        proc = subprocess.run(
            command,
            cwd=args.cwd,
            text=True,
            capture_output=True,
            check=False,
        )
        duration_s = round(time.perf_counter() - t0, 3)
        status = "pass" if proc.returncode == args.expected_exit_code else "fail"
        if status == "fail":
            fail_count += 1

        run_id = f"run_{idx:03d}"
        _write_text(run_dir / f"{run_id}.stdout.log", proc.stdout or "")
        _write_text(run_dir / f"{run_id}.stderr.log", proc.stderr or "")

        runs.append(
            {
                "run": idx,
                "status": status,
                "exit_code": proc.returncode,
                "duration_s": duration_s,
                "stdout_log": f"{run_id}.stdout.log",
                "stderr_log": f"{run_id}.stderr.log",
            }
        )

        print(f"[{idx}/{args.runs}] {status} exit={proc.returncode} duration={duration_s}s")
        if status == "fail" and args.stop_on_failure:
            break

    finished_utc = _utc_now()
    executed = len(runs)
    pass_count = executed - fail_count
    pass_rate_percent = round((pass_count / executed) * 100.0, 2) if executed else 0.0
    meets_threshold = pass_rate_percent >= float(args.min_pass_rate)
    all_pass = meets_threshold and executed == args.runs
    summary = {
        "status": "PASS" if all_pass else "FAIL",
        "started_utc": started_utc,
        "finished_utc": finished_utc,
        "label": args.label,
        "runs_requested": args.runs,
        "runs_executed": executed,
        "pass_count": pass_count,
        "fail_count": fail_count,
        "pass_rate_percent": pass_rate_percent,
        "min_pass_rate_percent": float(args.min_pass_rate),
        "expected_exit_code": int(args.expected_exit_code),
        "meets_threshold": meets_threshold,
        "stop_on_failure": bool(args.stop_on_failure),
        "cwd": str(Path(args.cwd).resolve()),
        "command": command,
        "run_dir": str(run_dir.resolve()),
        "runs": runs,
    }

    summary_json = run_dir / "summary.json"
    summary_md = run_dir / "summary.md"
    _write_text(summary_json, json.dumps(summary, indent=2))

    md_lines = [
        "# Stability Series Report",
        "",
        f"- Status: **{summary['status']}**",
        f"- Label: `{args.label}`",
        f"- Requested runs: `{args.runs}`",
        f"- Executed runs: `{executed}`",
        f"- Pass: `{pass_count}`",
        f"- Fail: `{fail_count}`",
        f"- Passrate: `{pass_rate_percent}%`",
        f"- Threshold: `>= {float(args.min_pass_rate):.1f}%`",
        f"- Expected exit code: `{int(args.expected_exit_code)}`",
        f"- Started (UTC): `{started_utc}`",
        f"- Finished (UTC): `{finished_utc}`",
        f"- CWD: `{summary['cwd']}`",
        f"- Command: `{ ' '.join(command) }`",
        "",
        "## Runs",
        "",
        "| Run | Status | Exit | Duration (s) |",
        "|---:|---|---:|---:|",
    ]
    for r in runs:
        md_lines.append(
            f"| {r['run']} | {r['status']} | {r['exit_code']} | {r['duration_s']} |"
        )
    _write_text(summary_md, "\n".join(md_lines) + "\n")

    print(f"Report written: {summary_json}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
