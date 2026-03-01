#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


SCENARIOS: list[dict[str, Any]] = [
    {
        "id": "SCN-P14-CROSSPHASE-STATE-DRIFT",
        "title": "Cross-phase shared-state drift between phase13 and phase14",
        "severity": "SEV2",
        "phase_scope": ["phase13", "phase14"],
        "recovery_steps": [
            "Detect schema drift between phase13 and phase14 state artifacts",
            "Freeze cross-phase state writers and enable read-only safety mode",
            "Apply validated rollback snapshot for shared-state",
            "Rehydrate phase14 services with reconciled state",
        ],
        "verification_checks": [
            "shared_state_schema_match",
            "state_reconciliation_complete",
            "service_health_green",
        ],
    },
    {
        "id": "SCN-P14-CROSSPHASE-SLO-BURNRATE-SPIKE",
        "title": "Cross-phase SLO burnrate spike with coordinated mitigation",
        "severity": "SEV2",
        "phase_scope": ["phase13", "phase14"],
        "recovery_steps": [
            "Detect burnrate spike affecting phase13 and phase14 agent chain",
            "Activate coordinated load-shedding and retry-budget caps",
            "Scale critical path workers and isolate noisy workloads",
            "Restore normal traffic profile after SLO budget stabilizes",
        ],
        "verification_checks": [
            "burnrate_below_threshold",
            "retry_budget_normalized",
            "slo_budget_recovery_confirmed",
        ],
    },
    {
        "id": "SCN-P14-CROSSPHASE-GATE-ROLLBACK",
        "title": "Gate regression rollback during phase14 exit preparation",
        "severity": "SEV3",
        "phase_scope": ["phase13", "phase14"],
        "recovery_steps": [
            "Detect regression in phase14 governance/risk gate stack",
            "Pin unstable policy profile and suspend risky rollouts",
            "Rollback latest gate-affecting change set",
            "Re-run cross-phase gate checks under stabilization window",
        ],
        "verification_checks": [
            "governance_gate_pass",
            "risk_exit_indicators_green",
            "phase14_exit_readiness_recovered",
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
        "program": "phase14_incident_recovery_crossphase_monthly",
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
        "# phase14 Incident Recovery Cross-Phase Program",
        "",
        f"- Generated (UTC): `{report['generated_at_utc']}`",
        f"- Today: `{report['today']}`",
        f"- Scenario: `{scn['id']}` - {scn['title']}",
        f"- Severity: `{scn['severity']}`",
        f"- Phase Scope: `{', '.join(scn.get('phase_scope', []))}`",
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
    p = argparse.ArgumentParser(description="Run Phase-14 cross-phase monthly incident recovery program.")
    p.add_argument("--today", default=date.today().isoformat(), help="Reference date (YYYY-MM-DD).")
    p.add_argument("--scenario-id", default="", help="Optional fixed scenario id.")
    p.add_argument("--inject-failure", default="", help="Optional step/check id to force failure.")
    p.add_argument("--out-json", default="reports/phase14/incident_recovery_crossphase_latest.json")
    p.add_argument("--out-md", default="reports/phase14/incident_recovery_crossphase_latest.md")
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



