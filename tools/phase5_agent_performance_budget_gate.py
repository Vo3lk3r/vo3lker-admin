#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def evaluate_budget_gate(
    *,
    budgets: dict[str, Any],
    metrics: dict[str, Any],
    profile: str,
) -> dict[str, Any]:
    profiles = budgets.get("profiles", {})
    profile_cfg = profiles.get(profile, {})
    if not profile_cfg:
        return {
            "generated_at_utc": _utc_now(),
            "profile": profile,
            "status": "FAIL",
            "violation_count": 1,
            "violations": [f"UNKNOWN_PROFILE:{profile}"],
            "checks": [],
        }
    required_agents: list[str] = profile_cfg.get("required_agents", [])
    budget_by_agent: dict[str, dict[str, Any]] = profile_cfg.get("agents", {})
    metric_agents: list[dict[str, Any]] = metrics.get("agents", [])

    seen_agents: set[str] = set()
    violations: list[str] = []
    checks: list[dict[str, Any]] = []

    for entry in metric_agents:
        agent_name = str(entry.get("agent", "")).strip()
        if not agent_name:
            violations.append("MISSING_AGENT_NAME_IN_METRICS")
            continue

        seen_agents.add(agent_name)
        duration_seconds = float(entry.get("duration_seconds", 0.0))
        retries_used = int(entry.get("retries_used", 0))

        budget = budget_by_agent.get(agent_name)
        if not budget:
            violations.append(f"UNBUDGETED_AGENT:{agent_name}")
            checks.append(
                {
                    "agent": agent_name,
                    "status": "fail",
                    "reason": "no budget configured",
                }
            )
            continue

        max_duration = float(budget.get("max_duration_seconds", 0.0))
        max_retries = int(budget.get("max_retries", 0))
        agent_status = "pass"
        reasons: list[str] = []

        if duration_seconds > max_duration:
            violations.append(f"DURATION_BUDGET_EXCEEDED:{agent_name}")
            agent_status = "fail"
            reasons.append(f"duration {duration_seconds:.2f}s > budget {max_duration:.2f}s")
        if retries_used > max_retries:
            violations.append(f"RETRY_BUDGET_EXCEEDED:{agent_name}")
            agent_status = "fail"
            reasons.append(f"retries {retries_used} > budget {max_retries}")

        checks.append(
            {
                "agent": agent_name,
                "status": agent_status,
                "duration_seconds": duration_seconds,
                "duration_budget_seconds": max_duration,
                "retries_used": retries_used,
                "retry_budget": max_retries,
                "reason": "; ".join(reasons) if reasons else "",
            }
        )

    for required in required_agents:
        if required not in seen_agents:
            violations.append(f"REQUIRED_AGENT_MISSING:{required}")
            checks.append(
                {
                    "agent": required,
                    "status": "fail",
                    "reason": "required agent missing in metrics",
                }
            )

    status = "PASS" if not violations else "FAIL"
    return {
        "generated_at_utc": _utc_now(),
        "profile": profile,
        "status": status,
        "violation_count": len(violations),
        "violations": violations,
        "checks": checks,
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Phase5 Agent Performance Budget Snapshot",
        "",
        f"- Generated: {report['generated_at_utc']}",
        f"- Profile: `{report['profile']}`",
        f"- Status: `{report['status']}`",
        f"- Violation count: `{report['violation_count']}`",
        "",
        "## Checks",
        "",
        "| Agent | Status | Duration | Budget | Retries | Retry Budget |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for c in report["checks"]:
        lines.append(
            "| {agent} | {status} | {duration} | {budget} | {retries} | {retry_budget} |".format(
                agent=c.get("agent", ""),
                status=c.get("status", ""),
                duration=c.get("duration_seconds", "-"),
                budget=c.get("duration_budget_seconds", "-"),
                retries=c.get("retries_used", "-"),
                retry_budget=c.get("retry_budget", "-"),
            )
        )
    if report["violations"]:
        lines.append("")
        lines.append("## Violations")
        lines.append("")
        for violation in report["violations"]:
            lines.append(f"- `{violation}`")
    lines.append("")
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate per-agent performance budgets.")
    parser.add_argument(
        "--budgets",
        default="config/agent_performance_budgets.json",
        help="Budget configuration path.",
    )
    parser.add_argument(
        "--metrics",
        default="reports/phase5/agent_performance_metrics_latest.json",
        help="Agent performance metrics path.",
    )
    parser.add_argument(
        "--profile",
        default="phase5_default",
        help="Budget profile name.",
    )
    parser.add_argument(
        "--out-json",
        default="reports/phase5/agent_performance_budget_gate_latest.json",
        help="Output JSON report path.",
    )
    parser.add_argument(
        "--out-md",
        default="reports/phase5/agent_performance_budget_gate_latest.md",
        help="Output Markdown report path.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Return exit code 10 when violations exist.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    budgets = _load_json(Path(args.budgets))
    metrics = _load_json(Path(args.metrics))

    report = evaluate_budget_gate(
        budgets=budgets,
        metrics=metrics,
        profile=args.profile,
    )

    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    _write_text(out_json, json.dumps(report, indent=2) + "\n")
    _write_text(out_md, render_markdown(report))

    print(
        json.dumps(
            {
                "status": report["status"],
                "violation_count": report["violation_count"],
                "out_json": str(out_json),
                "out_md": str(out_md),
            }
        )
    )

    if args.strict and report["violation_count"] > 0:
        return 10
    return 0


if __name__ == "__main__":
    sys.exit(main())
