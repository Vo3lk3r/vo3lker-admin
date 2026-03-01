#!/usr/bin/env python3
"""One-click release readiness summary."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def _load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kpi", default="reports/kpi_snapshot_weekly.json")
    parser.add_argument("--governance", default="reports/governance_decision_tiers.json")
    parser.add_argument("--security", default="reports/security_findings_summary.json")
    parser.add_argument("--out", default="reports/release_readiness.json")
    args = parser.parse_args()

    score = _load_json(Path(args.kpi))
    kpis = score.get("kpis", [])
    gov = _load_json(Path(args.governance))
    sec = _load_json(Path(args.security))

    red = [k for k in kpis if k.get("status") == "red"]
    yellow = [k for k in kpis if k.get("status") == "yellow"]
    low_signal = int(gov.get("low_signal_like", 0))
    high_risk = int(gov.get("high_risk_like", 0))
    open_critical = int(sec.get("open_critical", 0))

    hard_fail_reasons: list[str] = []
    if red:
        hard_fail_reasons.append("red_kpis_present")
    if open_critical > 0:
        hard_fail_reasons.append("open_critical_security_findings")
    if high_risk == 0 and low_signal > 0:
        hard_fail_reasons.append("governance_signal_weak_no_high_risk_decisions")

    go = len(hard_fail_reasons) == 0

    result = {
        "go": go,
        "summary": {
            "red_kpis": len(red),
            "yellow_kpis": len(yellow),
            "green_kpis": len([k for k in kpis if k.get("status") == "green"]),
            "open_critical_security_findings": open_critical,
            "governance_high_risk_like": high_risk,
            "governance_low_signal_like": low_signal
        },
        "red_items": [k.get("kpi_name") for k in red],
        "yellow_items": [k.get("kpi_name") for k in yellow],
        "hard_fail_reasons": hard_fail_reasons
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if go else 10


if __name__ == "__main__":
    raise SystemExit(main())
