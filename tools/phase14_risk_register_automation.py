#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _norm_text(value: str) -> str:
    return value.strip().strip("`").strip()


def _norm_priority(value: str) -> str:
    raw = _norm_text(value).upper()
    if raw in {"HIGH", "H"}:
        return "HIGH"
    if raw in {"MED", "MEDIUM", "M"}:
        return "MED"
    if raw in {"LOW", "L"}:
        return "LOW"
    return "UNKNOWN"


def _norm_level(value: str) -> str:
    raw = _norm_text(value).lower()
    if raw in {"high", "h"}:
        return "High"
    if raw in {"medium", "med", "m"}:
        return "Medium"
    if raw in {"low", "l"}:
        return "Low"
    return "Unknown"


def _norm_status(value: str) -> str:
    raw = _norm_text(value).lower()
    if raw in {"open", "active", "new"}:
        return "Open"
    if raw in {"closed", "done", "resolved"}:
        return "Closed"
    return "Unknown"


def _score(level: str) -> int:
    if level == "High":
        return 3
    if level == "Medium":
        return 2
    if level == "Low":
        return 1
    return 0


def _expected_priority(impact: str, likelihood: str) -> str:
    total = _score(impact) + _score(likelihood)
    if total >= 6:
        return "HIGH"
    if total >= 4:
        return "MED"
    if total >= 2:
        return "LOW"
    return "UNKNOWN"


def _parse_risk_table(markdown: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    lines = markdown.splitlines()
    for line in lines:
        if not line.strip().startswith("|"):
            continue
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cols) != 10:
            continue
        if cols[0] in {"ID", "---"} or cols[0].startswith("---"):
            continue
        rows.append(
            {
                "id": cols[0],
                "risk": cols[1],
                "evidence": cols[2],
                "impact": cols[3],
                "likelihood": cols[4],
                "priority": cols[5],
                "mitigation": cols[6],
                "owner": cols[7],
                "target_date": cols[8],
                "status": cols[9],
            }
        )
    return rows


def _aging_threshold_days(priority: str) -> int:
    if priority == "HIGH":
        return 3
    if priority == "MED":
        return 7
    if priority == "LOW":
        return 14
    return 0


def _has_exception(row: dict[str, str], exception_token: str) -> bool:
    token = _norm_text(exception_token)
    if not token:
        return False
    haystack = " ".join([row.get("risk", ""), row.get("evidence", ""), row.get("mitigation", "")])
    return token.lower() in haystack.lower()


def _owner_unassigned(owner: str) -> bool:
    raw = _norm_text(owner).lower()
    return raw in {"", "tbd", "unassigned", "none", "unknown", "-"}


def evaluate_risks(risks: list[dict[str, str]], *, today: date, exception_token: str) -> dict[str, Any]:
    triage_mismatches: list[dict[str, Any]] = []
    alerts: list[dict[str, Any]] = []
    normalized_rows: list[dict[str, Any]] = []
    warn_count = 0
    critical_count = 0

    open_high_count = 0
    open_high_without_exception_count = 0
    owner_unassigned_open_count = 0
    overdue_open_count = 0
    missing_target_open_count = 0

    for row in risks:
        impact = _norm_level(row.get("impact", ""))
        likelihood = _norm_level(row.get("likelihood", ""))
        actual_priority = _norm_priority(row.get("priority", ""))
        expected_priority = _expected_priority(impact, likelihood)
        status = _norm_status(row.get("status", ""))
        target_raw = _norm_text(row.get("target_date", ""))
        due_date: date | None
        try:
            due_date = date.fromisoformat(target_raw)
        except ValueError:
            due_date = None

        due_in_days: int | None = None
        if due_date:
            due_in_days = (due_date - today).days

        if expected_priority != "UNKNOWN" and actual_priority != expected_priority:
            triage_mismatches.append(
                {
                    "id": row.get("id"),
                    "expected_priority": expected_priority,
                    "actual_priority": actual_priority,
                    "impact": impact,
                    "likelihood": likelihood,
                }
            )

        if status == "Open":
            if actual_priority == "HIGH":
                open_high_count += 1
                if not _has_exception(row, exception_token):
                    open_high_without_exception_count += 1
            if _owner_unassigned(row.get("owner", "")):
                owner_unassigned_open_count += 1

            if due_in_days is None:
                missing_target_open_count += 1
                alerts.append(
                    {
                        "id": row.get("id"),
                        "severity": "warn",
                        "type": "missing_target_date",
                        "detail": "target_date missing or invalid",
                    }
                )
                warn_count += 1
            elif due_in_days < 0:
                overdue_open_count += 1
                severity = "critical" if actual_priority == "HIGH" else "warn"
                alerts.append(
                    {
                        "id": row.get("id"),
                        "severity": severity,
                        "type": "overdue",
                        "detail": f"{abs(due_in_days)} days overdue",
                    }
                )
                if severity == "critical":
                    critical_count += 1
                else:
                    warn_count += 1
            else:
                threshold = _aging_threshold_days(actual_priority)
                if threshold > 0 and due_in_days <= threshold:
                    alerts.append(
                        {
                            "id": row.get("id"),
                            "severity": "warn",
                            "type": "due_soon",
                            "detail": f"due in {due_in_days} days",
                        }
                    )
                    warn_count += 1

        normalized_rows.append(
            {
                "id": row.get("id"),
                "impact": impact,
                "likelihood": likelihood,
                "actual_priority": actual_priority,
                "expected_priority": expected_priority,
                "status": status,
                "owner": _norm_text(row.get("owner", "")),
                "target_date": target_raw,
                "due_in_days": due_in_days,
                "exception_approved": _has_exception(row, exception_token),
            }
        )

    triage_status = "pass" if not triage_mismatches else "fail"
    if critical_count > 0:
        aging_status = "fail"
    elif warn_count > 0:
        aging_status = "partial"
    else:
        aging_status = "pass"
    parsing_status = "pass" if risks else "fail"

    if open_high_without_exception_count > 0 or owner_unassigned_open_count > 0:
        exit_status = "fail"
    elif overdue_open_count > 0 or missing_target_open_count > 0:
        exit_status = "partial"
    else:
        exit_status = "pass"

    statuses = [parsing_status, triage_status, aging_status, exit_status]
    overall = "pass"
    if any(s == "fail" for s in statuses):
        overall = "fail"
    elif any(s == "partial" for s in statuses):
        overall = "partial"

    return {
        "today": today.isoformat(),
        "overall_status": overall,
        "signals": {
            "risk_table_parsing": {
                "status": parsing_status,
                "details": {"risk_count": len(risks)},
            },
            "triage_consistency": {
                "status": triage_status,
                "details": {"mismatch_count": len(triage_mismatches), "mismatches": triage_mismatches},
            },
            "aging_alerts": {
                "status": aging_status,
                "details": {
                    "warn_count": warn_count,
                    "critical_count": critical_count,
                    "alerts": alerts,
                },
            },
            "exit_indicators": {
                "status": exit_status,
                "details": {
                    "open_high_count": open_high_count,
                    "open_high_without_exception_count": open_high_without_exception_count,
                    "owner_unassigned_open_count": owner_unassigned_open_count,
                    "overdue_open_count": overdue_open_count,
                    "missing_target_open_count": missing_target_open_count,
                    "exception_token": exception_token,
                },
            },
        },
        "normalized_risks": normalized_rows,
    }


def render_md(report: dict[str, Any], source_path: str) -> str:
    sig = report["signals"]
    triage = sig["triage_consistency"]["details"]
    aging = sig["aging_alerts"]["details"]
    exit_ind = sig["exit_indicators"]["details"]
    lines = [
        "# phase14 Risk Register Automation",
        "",
        f"- Generated (UTC): `{report['generated_at_utc']}`",
        f"- Source: `{source_path}`",
        f"- Today: `{report['today']}`",
        f"- Overall Status: `{report['overall_status']}`",
        "",
        "| Signal | Status |",
        "|---|---|",
        f"| risk_table_parsing | {sig['risk_table_parsing']['status']} |",
        f"| triage_consistency | {sig['triage_consistency']['status']} |",
        f"| aging_alerts | {sig['aging_alerts']['status']} |",
        f"| exit_indicators | {sig['exit_indicators']['status']} |",
        "",
        f"- Triage mismatches: `{triage['mismatch_count']}`",
        f"- Aging warnings: `{aging['warn_count']}`",
        f"- Aging criticals: `{aging['critical_count']}`",
        f"- Open HIGH risks: `{exit_ind['open_high_count']}`",
        f"- Open HIGH without exception: `{exit_ind['open_high_without_exception_count']}`",
        f"- Open risks without owner: `{exit_ind['owner_unassigned_open_count']}`",
        "",
    ]
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Automate risk register triage checks, aging alerts, and phase14 exit indicators.")
    p.add_argument("--risk-md", default="docs/runbooks/PHASE13_RISK_REGISTER_2026-03-01.md")
    p.add_argument("--today", default=date.today().isoformat(), help="Reference date in YYYY-MM-DD.")
    p.add_argument("--out-json", default="reports/phase14/risk_register_automation_latest.json")
    p.add_argument("--out-md", default="reports/phase14/risk_register_automation_latest.md")
    p.add_argument("--exception-token", default="[EXCEPTION_APPROVED]")
    p.add_argument("--strict", action="store_true", help="Exit 10 on fail/unknown signal status.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    risk_path = Path(args.risk_md)
    text = risk_path.read_text(encoding="utf-8") if risk_path.exists() else ""
    rows = _parse_risk_table(text)
    try:
        today = date.fromisoformat(args.today)
    except ValueError:
        print(json.dumps({"error": "invalid_today"}))
        return 2

    eval_report = evaluate_risks(rows, today=today, exception_token=args.exception_token)
    report = {
        "generated_at_utc": _utc_now(),
        "schema_version": "1.0",
        "gate": "phase14_risk_register_automation",
        "source_risk_register": str(risk_path).replace("\\", "/"),
        **eval_report,
    }

    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(render_md(report, str(risk_path).replace("\\", "/")), encoding="utf-8")

    strict_fail = False
    if args.strict:
        for signal in report["signals"].values():
            if signal["status"] in {"fail", "unknown"}:
                strict_fail = True
                break
    print(
        json.dumps(
            {
                "overall_status": report["overall_status"],
                "triage_mismatch_count": report["signals"]["triage_consistency"]["details"]["mismatch_count"],
                "critical_count": report["signals"]["aging_alerts"]["details"]["critical_count"],
                "open_high_without_exception_count": report["signals"]["exit_indicators"]["details"][
                    "open_high_without_exception_count"
                ],
                "strict_fail": strict_fail,
            }
        )
    )
    return 10 if strict_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())



