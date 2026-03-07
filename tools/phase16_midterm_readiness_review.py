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
            row = json.loads(line)
        except Exception:
            continue
        if str(row.get("id", "")).strip() == decision_id:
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
) -> dict[str, Any]:
    return {
        "id": risk_id,
        "risk": title,
        "evidence": evidence,
        "impact": impact,
        "likelihood": likelihood,
        "priority": priority,
        "mitigation": mitigation,
        "owner": owner,
        "target_date": (date.today() + timedelta(days=days)).isoformat(),
        "status": "Open",
    }


def run_review(
    *,
    governance: dict[str, Any] | None,
    risk_automation: dict[str, Any] | None,
    incident_monthly: dict[str, Any] | None,
    lifecycle: dict[str, Any] | None,
    slo: dict[str, Any] | None,
    compliance_pack: dict[str, Any] | None,
    ledger_ok: bool,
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

    gov_status = str((governance or {}).get("overall_status", "")).lower()
    add_check("phase16 governance snapshot available", governance is not None, "governance snapshot loaded")
    add_check("phase16 governance not fail", gov_status in {"pass", "partial"}, f"overall_status={gov_status}", severity="risk")

    risk_status = str((risk_automation or {}).get("overall_status", "")).lower()
    add_check("Risk automation status pass", risk_status == "pass", f"risk_automation={risk_status}")

    incident_status = str((incident_monthly or {}).get("status", "")).upper()
    add_check("Incident recovery crossphase pass", incident_status == "PASS", f"incident_status={incident_status}")

    lifecycle_valid = bool((lifecycle or {}).get("valid") is True)
    add_check("Eval profile lifecycle valid", lifecycle_valid, f"lifecycle_valid={lifecycle_valid}")

    slo_status = str((slo or {}).get("status", "")).lower()
    add_check("Cross-agent slo burnrate not fail", slo_status in {"pass", "warn"}, f"slo_status={slo_status}", severity="risk")

    compliance_status = str((compliance_pack or {}).get("status", "")).upper()
    add_check("Compliance evidence pack pass", compliance_status == "PASS", f"compliance_status={compliance_status}")

    add_check("Decision ledger contains P16-09 decision", ledger_ok, "expected decision id present")

    if gov_status == "partial":
        risks.append(
            _mk_risk(
                risk_id="R-P16-MID-001",
                title="Governance status remains partial at phase16 midterm",
                evidence="docs/runbooks/PHASE16_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-07.json",
                impact="Medium",
                likelihood="Medium",
                priority="MED",
                mitigation="Close remaining partial governance signals before phase16 exit gate preparation.",
                owner="Ops",
                days=14,
            )
        )
    if slo_status == "warn":
        risks.append(
            _mk_risk(
                risk_id="R-P16-MID-002",
                title="Cross-agent SLO burnrate warning active",
                evidence="docs/runbooks/PHASE16_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-07.json",
                impact="Medium",
                likelihood="High",
                priority="MED",
                mitigation="Execute burnrate escalation path and stabilize warned agent within 2 weekly cycles.",
                owner="Ops + Agent Owner",
                days=10,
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
        "gate": "phase16_midterm_readiness_review",
        "overall_decision": overall,
        "check_count": len(checks),
        "blocking_fail_count": len(blocking_fails),
        "risk_count": len(risks),
        "checks": checks,
    }
    return report, risks


def _render_review_md(report: dict[str, Any]) -> str:
    lines = [
        "# phase16 Midterm Readiness Review",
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
        "# phase16_RISK_REGISTER_2026-03-07.md",
        "",
        "Status: ACTIVE  ",
        "Datum: 2026-03-07  ",
        "Scope: Phase-16 P16-09 (Midterm-Readiness-Review)",
        "",
        "| ID | Risiko | Evidenz | Impact | Eintritt | Prioritaet | Massnahme | Owner | Zieltermin | Status |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    if not risks:
        lines.append("| R-P16-MID-000 | Keine offenen Midterm-Risiken | n/a | n/a | n/a | LOW | Monitoring fortsetzen | Ops | 2026-03-31 | Closed |")
    else:
        for r in risks:
            lines.append(
                f"| {r['id']} | {r['risk']} | `{r['evidence']}` | {r['impact']} | {r['likelihood']} | {r['priority']} | {r['mitigation']} | {r['owner']} | {r['target_date']} | {r['status']} |"
            )
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run phase16 midterm readiness review and refresh phase16 risk register.")
    p.add_argument("--governance-json", default="docs/runbooks/PHASE16_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-07.json")
    p.add_argument("--risk-automation-json", default="docs/runbooks/PHASE16_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-07.json")
    p.add_argument("--incident-monthly-json", default="docs/runbooks/PHASE16_INCIDENT_RECOVERY_CROSSPHASE_SNAPSHOT_2026-03-07.json")
    p.add_argument("--lifecycle-json", default="docs/runbooks/PHASE16_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-07.json")
    p.add_argument("--cross-agent-slo-json", default="docs/runbooks/PHASE16_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-07.json")
    p.add_argument("--compliance-pack-json", default="docs/runbooks/PHASE16_COMPLIANCE_EVIDENCE_PACK_SNAPSHOT_2026-03-07.json")
    p.add_argument("--decision-ledger", default="governance/decisions.jsonl")
    p.add_argument("--required-decision-id", default="DEC-2026-03-07-146")
    p.add_argument("--out-review-json", default="docs/runbooks/PHASE16_MIDTERM_READINESS_REVIEW_2026-03-07.json")
    p.add_argument("--out-review-md", default="docs/runbooks/PHASE16_MIDTERM_READINESS_REVIEW_2026-03-07.md")
    p.add_argument("--out-risk-md", default="docs/runbooks/PHASE16_RISK_REGISTER_2026-03-07.md")
    p.add_argument("--strict", action="store_true", help="Exit 10 when overall_decision is NO_GO.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    report, risks = run_review(
        governance=_read_json(Path(args.governance_json)),
        risk_automation=_read_json(Path(args.risk_automation_json)),
        incident_monthly=_read_json(Path(args.incident_monthly_json)),
        lifecycle=_read_json(Path(args.lifecycle_json)),
        slo=_read_json(Path(args.cross_agent_slo_json)),
        compliance_pack=_read_json(Path(args.compliance_pack_json)),
        ledger_ok=_has_decision_id(Path(args.decision_ledger), args.required_decision_id),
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

    print(
        json.dumps(
            {
                "overall_decision": report["overall_decision"],
                "risk_count": report["risk_count"],
                "blocking_fail_count": report["blocking_fail_count"],
            }
        )
    )
    if args.strict and report["overall_decision"] == "NO_GO":
        return 10
    return 0


if __name__ == "__main__":
    raise SystemExit(main())







