#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_slug(value: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in value).strip("_")
    return cleaned or "recovery_drill"


def _default_steps(include_smoke: bool) -> list[dict[str, str]]:
    steps = [
        {"id": "doctor", "command": "pwsh ./vo3lkr.ps1 doctor"},
        {"id": "automations_doctor", "command": "pwsh ./vo3lkr.ps1 automations-manager:doctor"},
        {"id": "paths", "command": "pwsh ./vo3lkr.ps1 paths"},
        {"id": "cleanup_plan", "command": "pwsh ./vo3lkr.ps1 cleanup -Plan"},
    ]
    if include_smoke:
        steps.append({"id": "verify_smoke", "command": "pwsh ./vo3lkr.ps1 verify -Smoke -SkipStatepack"})
    return steps


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a quarterly recovery drill and generate evidence reports.")
    parser.add_argument("--label", default="quarterly", help="Logical drill label (default: quarterly)")
    parser.add_argument("--out-dir", default="reports/phase4/recovery_drills", help="Base output directory")
    parser.add_argument("--cwd", default=".", help="Working directory for command execution")
    parser.add_argument("--dry-run", action="store_true", help="Do not execute commands; mark steps as dryrun")
    parser.add_argument(
        "--include-smoke",
        action="store_true",
        help="Include smoke verify step (`verify -Smoke -SkipStatepack`)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with 10 if one or more steps fail (ignored in --dry-run mode).",
    )
    parser.add_argument("--out-json", default="", help="Optional explicit summary JSON path")
    parser.add_argument("--out-md", default="", help="Optional explicit summary Markdown path")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    started = _utc_now()
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    label = _safe_slug(args.label)
    run_dir = Path(args.out_dir) / f"{timestamp}__{label}"
    run_dir.mkdir(parents=True, exist_ok=True)

    steps = _default_steps(include_smoke=args.include_smoke)
    results: list[dict[str, Any]] = []
    fail_count = 0

    for index, step in enumerate(steps, start=1):
        step_id = step["id"]
        command = step["command"]
        stdout_file = run_dir / f"{index:02d}_{step_id}.stdout.log"
        stderr_file = run_dir / f"{index:02d}_{step_id}.stderr.log"

        if args.dry_run:
            _write_text(stdout_file, "")
            _write_text(stderr_file, "")
            result = {
                "step": step_id,
                "command": command,
                "status": "dryrun",
                "exit_code": 0,
                "stdout_log": stdout_file.name,
                "stderr_log": stderr_file.name,
            }
            print(f"[dryrun] {step_id}: {command}")
            results.append(result)
            continue

        proc = subprocess.run(
            command,
            cwd=args.cwd,
            text=True,
            capture_output=True,
            shell=True,
            check=False,
        )
        _write_text(stdout_file, proc.stdout or "")
        _write_text(stderr_file, proc.stderr or "")
        status = "ok" if proc.returncode == 0 else "fail"
        if status == "fail":
            fail_count += 1
        result = {
            "step": step_id,
            "command": command,
            "status": status,
            "exit_code": proc.returncode,
            "stdout_log": stdout_file.name,
            "stderr_log": stderr_file.name,
        }
        print(f"[{status}] {step_id} exit={proc.returncode}")
        results.append(result)

    finished = _utc_now()
    summary_status = "PASS" if fail_count == 0 else "FAIL"
    summary = {
        "generated_at_utc": finished,
        "started_at_utc": started,
        "finished_at_utc": finished,
        "label": args.label,
        "strict_mode": bool(args.strict),
        "dry_run": bool(args.dry_run),
        "cwd": str(Path(args.cwd).resolve()),
        "status": summary_status,
        "step_count": len(results),
        "fail_count": fail_count,
        "steps": results,
        "run_dir": str(run_dir.resolve()),
    }

    out_json = Path(args.out_json) if args.out_json else run_dir / "summary.json"
    out_md = Path(args.out_md) if args.out_md else run_dir / "summary.md"
    _write_text(out_json, json.dumps(summary, ensure_ascii=False, indent=2) + "\n")

    md_lines = [
        "# Phase4 Recovery Drill Report",
        "",
        f"- Generated: {summary['generated_at_utc']}",
        f"- Label: `{args.label}`",
        f"- Dry run: `{'YES' if args.dry_run else 'NO'}`",
        f"- Strict mode: `{'YES' if args.strict else 'NO'}`",
        f"- Status: `{summary_status}`",
        f"- Steps: `{summary['step_count']}`",
        f"- Failures: `{fail_count}`",
        "",
        "## Steps",
        "",
        "| # | Step | Status | Exit |",
        "|---:|---|---|---:|",
    ]
    for idx, step_result in enumerate(results, start=1):
        md_lines.append(
            f"| {idx} | {step_result['step']} | {step_result['status']} | {step_result['exit_code']} |"
        )
    _write_text(out_md, "\n".join(md_lines) + "\n")

    print(json.dumps({"status": summary_status, "fail_count": fail_count, "run_dir": summary["run_dir"]}))
    if args.dry_run:
        return 0
    if args.strict and fail_count > 0:
        return 10
    return 0


if __name__ == "__main__":
    sys.exit(main())
