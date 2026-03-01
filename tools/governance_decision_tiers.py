#!/usr/bin/env python3
"""Classify governance decisions and surface potential noise."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ledger", default="governance/decisions.jsonl")
    parser.add_argument("--rules", default="config/governance_decision_tiers.json")
    parser.add_argument("--out", default="reports/governance_decision_tiers.json")
    args = parser.parse_args()

    rules = json.loads(Path(args.rules).read_text(encoding="utf-8"))
    keywords = [k.lower() for k in rules.get("high_risk_keywords", [])]
    ledger = Path(args.ledger)
    if not ledger.exists():
        Path(args.out).write_text(json.dumps({"error": "missing ledger"}, indent=2), encoding="utf-8")
        print("[WARN] decision ledger missing")
        return 0

    total = 0
    high_risk = 0
    low_signal = 0
    for line in ledger.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        total += 1
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        text = " ".join(str(obj.get(k, "")) for k in ("decision", "reason", "title")).lower()
        if any(k in text for k in keywords):
            high_risk += 1
        else:
            low_signal += 1

    report = {
        "total_entries": total,
        "high_risk_like": high_risk,
        "low_signal_like": low_signal,
        "recommendation": "Split info-level events from strategic/risk decisions if low_signal_like is high."
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
