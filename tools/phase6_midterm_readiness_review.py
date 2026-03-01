#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _has_decision_id(path: Path, decision_id: str) -> bool:
    if not path.exists():
        return False
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        if str(obj.get("id", "")).strip() == decision_id:
            return True
    return False


def _mk_risk(
    *,
    risk_id: str,
    title: str,
    evidence: str,
    impact: str,
    likelihood: str,
    priority: str,
    mitigation: str,
    owner: str,
    days: int,
    status: str = "Open",
) -> dict[str, Any]:
    due = date.today() + timedelta(days=days)
    return {
        "id": risk_id,
        "risk": title,
        "evidence": evidence,
        "impact": impact,
        "likelihood": likelihood,
        "priority": priority,
        "mitigation": mitigation,
        "owner": owner,
        "target_date": due.isoformat(),
        "status": status,
    }


def run_review(
    *,
    dashboard: dict[str, Any] | None,
    trend_alert: dict[str, Any] | None,
    runtime: dict[str, Any] | None,
    shared_state: dict[str, Any] | None,
    decision_ledger_ok: bool,
    operator_runbook_exists: bool,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    checks: list[dict[str, Any]] = []
    risks: list[dict[str, Any]] = []

    def add_check(name: str, ok: bool, detail: str, severity: str = "blocking") -> None:
        checks.append(
            {
                "check": name,
                "status": "pass" if ok else "fail",
                "severity": severity,
                "detail": detail,
            }
        )

    dash_exists = dashboard is not None
    add_check("Phase6 governance dashboard present", dash_exists, "dashboard snapshot loaded")

    phase5_status = (dashboard or {}).get("phases", {}).get("phase5", {}).get("status")
    phase6_status = (dashboard or {}).get("phases", {}).get("phase6", {}).get("status")
    phase4_status = (dashboard or {}).get("phases", {}).get("phase4", {}).get("status")
    add_check("Phase5 rollup status pass", phase5_status == "pass", f"phase5={phase5_status}")
    add_check("Phase6 rollup status pass", phase6_status == "pass", f"phase6={phase6_status}")
    add_check("Phase4 rollup is not fail", phase4_status in {"pass", "partial"}, f"phase4={phase4_status}", severity="risk")

    runtime_status = str((runtime or {}).get("status", "")).upper()
    add_check("Runtime resilience status pass", runtime_status == "PASS", f"runtime={runtime_status}")

    shared_valid = (shared_state or {}).get("valid") is True
    add_check("Shared-state v2 contract valid", shared_valid, f"shared_state_valid={shared_valid}")

    trend_status = str((trend_alert or {}).get("status", "")).lower()
    no_critical = trend_status in {"pass", "warn"}
    add_check("Performance trend has no critical alerts", no_critical, f"trend_status={trend_status}", severity="risk")

    add_check(
        "Operator escalation runbook exists",
        operator_runbook_exists,
        "phase6 operator escalation runbook present",
    )
    add_check(
        "Decision ledger contains P6-07 operator decision",
        decision_ledger_ok,
        "expected decision id present",
    )

    if phase4_status == "partial":
        risks.append(
            _mk_risk(
                risk_id="R-P6-MID-001",
                title="Phase-4 governance source remains partial",
                evidence="docs/runbooks/PHASE6_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json",
                impact="Medium",
                likelihood="Medium",
                priority="MED",
                mitigation="Refresh phase4 KPI inputs and close unknown flaky_ci signal.",
                owner="Ops",
                days=21,
            )
        )

    if trend_status == "warn":
        risks.append(
            _mk_risk(
                risk_id="R-P6-MID-002",
                title="Agent performance trend warning active",
                evidence="docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json",
                impact="Medium",
                likelihood="High",
                priority="MED",
                mitigation="Reduce retry utilization for content_build and monitor next 4 weekly points.",
                owner="Ops + Agent Maintainer",
                days=14,
            )
        )
    elif trend_status == "fail":
        risks.append(
            _mk_risk(
                risk_id="R-P6-MID-003",
                title="Critical performance trend alert",
                evidence="docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json",
                impact="High",
                likelihood="High",
                priority="HIGH",
                mitigation="Immediate budget correction and retry policy hardening before next phase checkpoint.",
                owner="Ops + Repo Owner",
                days=3,
            )
        )

    blocking_fails = [c for c in checks if c["status"] == "fail" and c["severity"] == "blocking"]
    if blocking_fails:
        overall = "NO_GO"
    elif risks:
        overall = "GO_WITH_RISKS"
    else:
        overall = "GO"

    report = {
        "generated_at_utc": _utc_now(),
        "schema_version": "1.0",
        "gate": "phase6_midterm_readiness_review",
        "overall_decision": overall,
        "check_count": len(checks),
        "blocking_fail_count": len(blocking_fails),
        "risk_count": len(risks),
        "checks": checks,
    }
    return report, risks


def _render_review_md(report: dict[str, Any]) -> str:
    lines = [
        "# Phase6 Midterm Readiness Review",
        "",
        f"- Generated (UTC): `{report['generated_at_utc']}`",
        f"- Overall Decision: `{report['overall_decision']}`",
        f"- Check Count: `{report['check_count']}`",
        f"- Blocking Fails: `{report['blocking_fail_count']}`",
        f"- Risk Count: `{report['risk_count']}`",
        "",
        "| Check | Status | Severity | Detail |",
        "|---|---|---|---|",
    ]
    for c in report["checks"]:
        lines.append(f"| {c['check']} | {c['status']} | {c['severity']} | {c['detail']} |")
    lines.append("")
    return "\n".join(lines)


def _render_risk_md(risks: list[dict[str, Any]]) -> str:
    lines = [
        "# PHASE6_RISK_REGISTER_2026-03-01.md",
        "",
        "Status: ACTIVE  ",
        "Datum: 2026-03-01  ",
        "Scope: Phase-6 P6-09 (Midterm-Readiness-Review)",
        "",
        "| ID | Risiko | Evidenz | Impact | Eintritt | Prioritaet | Massnahme | Owner | Zieltermin | Status |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    if not risks:
        lines.append("| R-P6-MID-000 | Keine offenen Midterm-Risiken | n/a | n/a | n/a | LOW | Monitoring fortsetzen | Ops | 2026-03-22 | Closed |")
    else:
        for r in risks:
            lines.append(
                f"| {r['id']} | {r['risk']} | `{r['evidence']}` | {r['impact']} | {r['likelihood']} | {r['priority']} | {r['mitigation']} | {r['owner']} | {r['target_date']} | {r['status']} |"
            )
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run Phase6 midterm readiness review and update risk register.")
    p.add_argument("--dashboard-json", default="docs/runbooks/PHASE6_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json")
    p.add_argument("--trend-alert-json", default="docs/runbooks/PHASE6_AGENT_PERFORMANCE_TREND_ALERT_2026-03-01.json")
    p.add_argument("--runtime-json", default="docs/runbooks/PHASE6_RUNTIME_RESILIENCE_REPORT_2026-03-01.json")
    p.add_argument("--shared-state-json", default="docs/runbooks/PHASE6_SHARED_STATE_V2_CHECK_REPORT_2026-03-01.json")
    p.add_argument("--operator-runbook", default="docs/runbooks/PHASE6_OPERATOR_ESCALATION_INCIDENT_RUNBOOK_DE.md")
    p.add_argument("--decision-ledger", default="governance/decisions.jsonl")
    p.add_argument("--required-decision-id", default="DEC-2026-03-01-027")
    p.add_argument("--out-review-json", default="docs/runbooks/PHASE6_MIDTERM_READINESS_REVIEW_2026-03-01.json")
    p.add_argument("--out-review-md", default="docs/runbooks/PHASE6_MIDTERM_READINESS_REVIEW_2026-03-01.md")
    p.add_argument("--out-risk-md", default="docs/runbooks/PHASE6_RISK_REGISTER_2026-03-01.md")
    p.add_argument("--strict", action="store_true", help="Exit 10 when overall_decision is NO_GO.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    dashboard = _read_json(Path(args.dashboard_json))
    trend = _read_json(Path(args.trend_alert_json))
    runtime = _read_json(Path(args.runtime_json))
    shared = _read_json(Path(args.shared_state_json))
    operator_runbook_exists = Path(args.operator_runbook).exists()
    ledger_ok = _has_decision_id(Path(args.decision_ledger), args.required_decision_id)

    report, risks = run_review(
        dashboard=dashboard,
        trend_alert=trend,
        runtime=runtime,
        shared_state=shared,
        decision_ledger_ok=ledger_ok,
        operator_runbook_exists=operator_runbook_exists,
    )

    out_review_json = Path(args.out_review_json)
    out_review_md = Path(args.out_review_md)
    out_risk_md = Path(args.out_risk_md)
    out_review_json.parent.mkdir(parents=True, exist_ok=True)
    out_review_md.parent.mkdir(parents=True, exist_ok=True)
    out_risk_md.parent.mkdir(parents=True, exist_ok=True)
    out_review_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_review_md.write_text(_render_review_md(report), encoding="utf-8")
    out_risk_md.write_text(_render_risk_md(risks), encoding="utf-8")

    print(json.dumps({"overall_decision": report["overall_decision"], "risk_count": report["risk_count"], "blocking_fail_count": report["blocking_fail_count"]}))
    if args.strict and report["overall_decision"] == "NO_GO":
        return 10
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
