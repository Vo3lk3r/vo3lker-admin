#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _step_ok(step: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"step": step, "status": "ok", "details": details or {}}


def _step_fail(step: str, reason: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = {"step": step, "status": "fail", "reason": reason, "details": details or {}}
    return payload


def run_drill(*, work_dir: Path, inject_failure: str) -> dict[str, Any]:
    work_dir.mkdir(parents=True, exist_ok=True)
    state_file = work_dir / "runtime_state.json"
    backup_file = work_dir / "runtime_state.backup.json"

    steps: list[dict[str, Any]] = []
    fail_count = 0

    # 1) Prepare state + backup
    base_state = {
        "version": 1,
        "mode": "operational",
        "generated_at_utc": _utc_now(),
    }
    _write_json(state_file, base_state)
    shutil.copy2(state_file, backup_file)
    backup_hash = _sha256(backup_file)
    steps.append(_step_ok("prepare_state", {"state_file": str(state_file), "backup_hash": backup_hash}))

    # 2) Inject runtime fault (corrupt active state)
    state_file.write_text("{corrupted_json", encoding="utf-8")
    steps.append(_step_ok("inject_fault", {"corruption": "invalid_json"}))

    # 3) Detect fault
    try:
        json.loads(state_file.read_text(encoding="utf-8"))
        steps.append(_step_fail("detect_fault", "fault_not_detected"))
        fail_count += 1
    except json.JSONDecodeError:
        steps.append(_step_ok("detect_fault", {"detected": True}))

    # 4) Recover from backup
    if inject_failure == "recover":
        steps.append(_step_fail("recover_from_backup", "injected_failure"))
        fail_count += 1
    else:
        shutil.copy2(backup_file, state_file)
        steps.append(_step_ok("recover_from_backup"))

    # 5) Verify recovered integrity
    if inject_failure == "verify":
        steps.append(_step_fail("verify_recovered_state", "injected_failure"))
        fail_count += 1
    else:
        restored_hash = _sha256(state_file)
        if restored_hash != backup_hash:
            steps.append(
                _step_fail(
                    "verify_recovered_state",
                    "hash_mismatch",
                    {"restored_hash": restored_hash, "backup_hash": backup_hash},
                )
            )
            fail_count += 1
        else:
            restored_state = json.loads(state_file.read_text(encoding="utf-8"))
            steps.append(_step_ok("verify_recovered_state", {"state_version": restored_state.get("version", -1)}))

    return {
        "generated_at_utc": _utc_now(),
        "status": "PASS" if fail_count == 0 else "FAIL",
        "fail_count": fail_count,
        "steps": steps,
        "work_dir": str(work_dir.resolve()),
    }


def _render_md(report: dict[str, Any]) -> str:
    lines = [
        "# Phase6 Runtime Resilience Drill Report",
        "",
        f"- Generated: {report['generated_at_utc']}",
        f"- Status: `{report['status']}`",
        f"- Fail count: `{report['fail_count']}`",
        "",
        "## Steps",
        "",
        "| Step | Status | Reason |",
        "|---|---|---|",
    ]
    for step in report["steps"]:
        lines.append(f"| {step['step']} | {step['status']} | {step.get('reason', '')} |")
    lines.append("")
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run phase-6 runtime resilience drill.")
    parser.add_argument("--work-dir", default="reports/phase6/runtime_resilience_workdir")
    parser.add_argument("--out-json", default="reports/phase6/runtime_resilience_latest.json")
    parser.add_argument("--out-md", default="reports/phase6/runtime_resilience_latest.md")
    parser.add_argument(
        "--inject-failure",
        choices=["", "recover", "verify"],
        default="",
        help="Inject failure in specific step for test validation.",
    )
    parser.add_argument("--strict", action="store_true", help="Return exit code 10 on FAIL.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    report = run_drill(work_dir=Path(args.work_dir), inject_failure=args.inject_failure)

    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(_render_md(report), encoding="utf-8")

    print(
        json.dumps(
            {
                "status": report["status"],
                "fail_count": report["fail_count"],
                "out_json": str(out_json),
                "out_md": str(out_md),
            }
        )
    )

    if args.strict and report["status"] != "PASS":
        return 10
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
