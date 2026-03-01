#!/usr/bin/env python3
"""Build Day-3 Go/No-Go decision report from gate artifacts."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quality-gate", default="reports/quality_gate/quality_gate_result.json")
    parser.add_argument("--branch-audit", default="reports/branch_protection_report_hardened.json")
    parser.add_argument("--readiness", default="reports/release_readiness.json")
    parser.add_argument("--security-summary", default="reports/security_findings_summary.json")
    parser.add_argument("--out-json", default="reports/quality_gate_go_no_go.json")
    parser.add_argument("--out-md", default="reports/quality_gate_go_no_go.md")
    args = parser.parse_args()

    qg = load_json(Path(args.quality_gate))
    ba = load_json(Path(args.branch_audit))
    rr = load_json(Path(args.readiness))
    sec = load_json(Path(args.security_summary))

    qg_fail = qg.get("status") == "fail"
    branch_fail = ba.get("status") == "fail"
    red_kpis = int(rr.get("summary", {}).get("red_kpis", 0))
    open_critical = int(sec.get("open_critical", 0))

    hard_reasons = []
    if qg_fail:
        hard_reasons.append("quality_gate_failed")
    if branch_fail:
        hard_reasons.append("branch_protection_policy_failed")
    if red_kpis > 0:
        hard_reasons.append("red_kpis_present")
    if open_critical > 0:
        hard_reasons.append("open_critical_security_findings")

    go = len(hard_reasons) == 0
    decision = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "go": go,
        "hard_fail_reasons": hard_reasons,
        "signals": {
            "quality_gate_status": qg.get("status", "unknown"),
            "branch_protection_status": ba.get("status", "unknown"),
            "red_kpis": red_kpis,
            "open_critical_security_findings": open_critical
        }
    }

    out_json = Path(args.out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(decision, indent=2), encoding="utf-8")

    lines = [
        "# Quality Gate Go/No-Go",
        f"Generated: {decision['generated_at_utc']}",
        "",
        f"- Decision: {'GO' if go else 'NO-GO'}",
        f"- Quality Gate: {decision['signals']['quality_gate_status']}",
        f"- Branch Protection Policy: {decision['signals']['branch_protection_status']}",
        f"- Red KPIs: {decision['signals']['red_kpis']}",
        f"- Open Critical Security Findings: {decision['signals']['open_critical_security_findings']}",
        "",
        "## Hard Fail Reasons",
    ]
    if hard_reasons:
        lines.extend([f"- {reason}" for reason in hard_reasons])
    else:
        lines.append("- none")

    Path(args.out_md).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(decision, indent=2))
    return 0 if go else 10


if __name__ == "__main__":
    raise SystemExit(main())
