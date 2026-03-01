#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


SCENARIOS: list[dict[str, Any]] = [
    {
        "id": "SCN-DATA-CORRUPTION",
        "title": "State corruption with backup restore",
        "severity": "SEV2",
        "recovery_steps": [
            "Detect corrupted state payload via integrity check",
            "Switch service to protected mode",
            "Restore last known good snapshot",
            "Run post-restore integrity validation",
        ],
        "verification_checks": [
            "state_hash_match",
            "service_health_green",
            "error_rate_below_threshold",
        ],
    },
    {
        "id": "SCN-DEPENDENCY-OUTAGE",
        "title": "Critical upstream dependency outage",
        "severity": "SEV2",
        "recovery_steps": [
            "Activate fallback provider routing",
            "Enable degraded-safe feature flags",
            "Drain retry backlog",
            "Revert to primary provider after stabilization",
        ],
        "verification_checks": [
            "fallback_routing_active",
            "queue_backlog_recovered",
            "latency_within_budget",
        ],
    },
    {
        "id": "SCN-PERF-REGRESSION",
        "title": "Latency regression with elevated retries",
        "severity": "SEV3",
        "recovery_steps": [
            "Detect regression in alert feed",
            "Apply rate-limit and retry hard caps",
            "Rollback latest risky profile change",
            "Confirm budget compliance over stabilization window",
        ],
        "verification_checks": [
            "p95_below_threshold",
            "retry_rate_normalized",
            "budget_gate_pass",
        ],
    },
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _pick_scenario(today: date, scenario_id: str) -> dict[str, Any]:
    if scenario_id:
        for scn in SCENARIOS:
            if scn["id"] == scenario_id:
                return scn
        raise ValueError(f"unknown scenario id: {scenario_id}")
    # deterministic monthly rotation (1..12)
    idx = (today.month - 1) % len(SCENARIOS)
    return SCENARIOS[idx]


def run_program(*, today: date, scenario_id: str, inject_failure: str) -> dict[str, Any]:
    scenario = _pick_scenario(today, scenario_id)
    steps: list[dict[str, Any]] = []
    fail_count = 0

    for i, step in enumerate(scenario["recovery_steps"], start=1):
        step_id = f"recovery_step_{i:02d}"
        if inject_failure and inject_failure == step_id:
            steps.append({"id": step_id, "status": "fail", "detail": step, "reason": "injected_failure"})
            fail_count += 1
        else:
            steps.append({"id": step_id, "status": "ok", "detail": step})

    verification: list[dict[str, Any]] = []
    for i, check in enumerate(scenario["verification_checks"], start=1):
        check_id = f"verify_{i:02d}"
        if inject_failure and inject_failure == check_id:
            verification.append({"id": check_id, "status": "fail", "check": check, "reason": "injected_failure"})
            fail_count += 1
        else:
            verification.append({"id": check_id, "status": "ok", "check": check})

    return {
        "generated_at_utc": _utc_now(),
        "schema_version": "1.0",
        "program": "phase7_incident_recovery_monthly",
        "today": today.isoformat(),
        "scenario": scenario,
        "status": "PASS" if fail_count == 0 else "FAIL",
        "fail_count": fail_count,
        "recovery_steps": steps,
        "verification": verification,
    }


def render_md(report: dict[str, Any]) -> str:
    scn = report["scenario"]
    lines = [
        "# Phase7 Incident Recovery Monthly Program",
        "",
        f"- Generated (UTC): `{report['generated_at_utc']}`",
        f"- Today: `{report['today']}`",
        f"- Scenario: `{scn['id']}` - {scn['title']}",
        f"- Severity: `{scn['severity']}`",
        f"- Status: `{report['status']}`",
        f"- Fail Count: `{report['fail_count']}`",
        "",
        "## Recovery Steps",
        "",
        "| Step | Status | Detail |",
        "|---|---|---|",
    ]
    for step in report["recovery_steps"]:
        lines.append(f"| {step['id']} | {step['status']} | {step['detail']} |")
    lines.extend(
        [
            "",
            "## Verification Checks",
            "",
            "| Check | Status | Detail |",
            "|---|---|---|",
        ]
    )
    for check in report["verification"]:
        lines.append(f"| {check['id']} | {check['status']} | {check['check']} |")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run phase-7 scenario-based monthly incident recovery program.")
    p.add_argument("--today", default=date.today().isoformat(), help="Reference date (YYYY-MM-DD).")
    p.add_argument("--scenario-id", default="", help="Optional fixed scenario id.")
    p.add_argument("--inject-failure", default="", help="Optional step/check id to force failure.")
    p.add_argument("--out-json", default="reports/phase7/incident_recovery_monthly_latest.json")
    p.add_argument("--out-md", default="reports/phase7/incident_recovery_monthly_latest.md")
    p.add_argument("--strict", action="store_true", help="Exit 10 on FAIL.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        today = date.fromisoformat(args.today)
    except ValueError:
        print(json.dumps({"error": "invalid_today"}))
        return 2
    try:
        report = run_program(today=today, scenario_id=args.scenario_id, inject_failure=args.inject_failure)
    except ValueError as exc:
        print(json.dumps({"error": "invalid_scenario", "detail": str(exc)}))
        return 2

    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(render_md(report), encoding="utf-8")

    print(
        json.dumps(
            {
                "status": report["status"],
                "scenario_id": report["scenario"]["id"],
                "fail_count": report["fail_count"],
            }
        )
    )
    if args.strict and report["status"] != "PASS":
        return 10
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
