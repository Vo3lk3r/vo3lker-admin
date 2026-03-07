#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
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


def _has_decision(path: Path, decision_id: str) -> bool:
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


def _risk_register_has_open_high(path: Path) -> bool:
    if not path.exists():
        return False
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        if line.startswith("|---"):
            continue
        cols = [c.strip() for c in line.strip("|").split("|")]
        if len(cols) < 10:
            continue
        priority = cols[5].upper()
        status = cols[9].lower()
        if priority == "HIGH" and status == "open":
            return True
    return False


def _criteria_paths() -> list[tuple[str, str]]:
    return [
        ("P16-01 kickoff acceptance", "docs/runbooks/PHASE16_KICKOFF_ACCEPTANCE_2026-03-07.md"),
        ("P16-02 KPI targets acceptance", "docs/runbooks/PHASE16_KPI_TARGETS_ACCEPTANCE_2026-03-07.md"),
        (
            "P16-03 governance dashboard acceptance",
            "docs/runbooks/PHASE16_GOVERNANCE_DASHBOARD_ACCEPTANCE_2026-03-07.md",
        ),
        (
            "P16-04 risk register automation acceptance",
            "docs/runbooks/PHASE16_RISK_REGISTER_AUTOMATION_ACCEPTANCE_2026-03-07.md",
        ),
        (
            "P16-05 incident recovery crossphase acceptance",
            "docs/runbooks/PHASE16_INCIDENT_RECOVERY_CROSSPHASE_ACCEPTANCE_2026-03-07.md",
        ),
        (
            "P16-06 eval profile lifecycle acceptance",
            "docs/runbooks/PHASE16_EVAL_PROFILE_LIFECYCLE_ACCEPTANCE_2026-03-07.md",
        ),
        (
            "P16-07 cross-agent SLO burnrate acceptance",
            "docs/runbooks/PHASE16_CROSS_AGENT_SLO_BURNRATE_ACCEPTANCE_2026-03-07.md",
        ),
        (
            "P16-08 compliance evidence pack acceptance",
            "docs/runbooks/PHASE16_COMPLIANCE_EVIDENCE_PACK_ACCEPTANCE_2026-03-07.md",
        ),
        ("P16-09 midterm readiness acceptance", "docs/runbooks/PHASE16_MIDTERM_READINESS_ACCEPTANCE_2026-03-07.md"),
        ("Phase-17 entry criteria document", "docs/runbooks/PHASE17_ENTRY_CRITERIA_2026-03-07.md"),
    ]


def run_gate(
    *,
    repo_root: Path,
    required_decision_id: str,
    risk_register_path: str,
    midterm_review_json_path: str,
) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    blocking_fail_count = 0

    for label, rel_path in _criteria_paths():
        ok = (repo_root / rel_path).exists()
        checks.append(
            {
                "check": label,
                "status": "pass" if ok else "fail",
                "severity": "blocking",
                "path": rel_path,
            }
        )
        if not ok:
            blocking_fail_count += 1

    decision_ok = _has_decision(repo_root / "governance/decisions.jsonl", required_decision_id)
    checks.append(
        {
            "check": "Decision ledger contains Phase-16 midterm decision",
            "status": "pass" if decision_ok else "fail",
            "severity": "blocking",
            "path": "governance/decisions.jsonl",
            "required_decision_id": required_decision_id,
        }
    )
    if not decision_ok:
        blocking_fail_count += 1

    risk_register = repo_root / risk_register_path
    open_high = _risk_register_has_open_high(risk_register)
    checks.append(
        {
            "check": "Risk register has no open HIGH risks",
            "status": "pass" if not open_high else "fail",
            "severity": "blocking",
            "path": risk_register_path,
            "open_high_detected": open_high,
        }
    )
    if open_high:
        blocking_fail_count += 1

    midterm = _read_json(repo_root / midterm_review_json_path)
    overall = str((midterm or {}).get("overall_decision", "")).upper()
    risk_signal_ok = overall in {"GO", "GO_WITH_RISKS"}
    checks.append(
        {
            "check": "Midterm readiness decision is not NO_GO",
            "status": "pass" if risk_signal_ok else "fail",
            "severity": "risk",
            "path": midterm_review_json_path,
            "midterm_decision": overall,
        }
    )

    risk_fail_count = sum(1 for c in checks if c["severity"] == "risk" and c["status"] == "fail")
    if blocking_fail_count > 0:
        decision = "NO_GO"
    elif risk_fail_count > 0:
        decision = "GO_WITH_RISKS"
    else:
        decision = "GO"

    return {
        "generated_at_utc": _utc_now(),
        "schema_version": "1.0",
        "gate": "phase16_exit_phase17_entry",
        "overall_decision": decision,
        "check_count": len(checks),
        "blocking_fail_count": blocking_fail_count,
        "risk_fail_count": risk_fail_count,
        "checks": checks,
    }


def _render_md(report: dict[str, Any]) -> str:
    lines = [
        "# Phase16 Exit / Phase17 Entry Gate Snapshot",
        "",
        f"- Generated (UTC): `{report['generated_at_utc']}`",
        f"- Overall Decision: `{report['overall_decision']}`",
        f"- Checks: `{report['check_count']}`",
        f"- Blocking Fails: `{report['blocking_fail_count']}`",
        f"- Risk Fails: `{report['risk_fail_count']}`",
        "",
        "| Check | Status | Severity | Evidence |",
        "|---|---|---|---|",
    ]
    for c in report["checks"]:
        lines.append(f"| {c['check']} | {c['status']} | {c['severity']} | `{c['path']}` |")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Validate phase16 exit criteria and produce phase16 entry gate decision.")
    p.add_argument("--repo-root", default=".")
    p.add_argument("--required-decision-id", default="DEC-2026-03-07-147")
    p.add_argument("--risk-register", default="docs/runbooks/PHASE16_RISK_REGISTER_2026-03-07.md")
    p.add_argument("--midterm-review-json", default="docs/runbooks/PHASE16_MIDTERM_READINESS_REVIEW_2026-03-07.json")
    p.add_argument("--out-json", default="reports/phase16/phase17_entry_gate_latest.json")
    p.add_argument("--out-md", default="reports/phase16/phase17_entry_gate_latest.md")
    p.add_argument("--strict", action="store_true", help="Exit 10 if decision is NO_GO.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    report = run_gate(
        repo_root=repo_root,
        required_decision_id=args.required_decision_id,
        risk_register_path=args.risk_register,
        midterm_review_json_path=args.midterm_review_json,
    )
    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(_render_md(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "overall_decision": report["overall_decision"],
                "blocking_fail_count": report["blocking_fail_count"],
                "risk_fail_count": report["risk_fail_count"],
            }
        )
    )
    if args.strict and report["overall_decision"] == "NO_GO":
        return 10
    return 0


if __name__ == "__main__":
    raise SystemExit(main())




