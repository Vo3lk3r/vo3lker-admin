#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path


def iso_now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", default="governance/decisions.jsonl")
    ap.add_argument("--id", required=True, help="Decision id to update (creates UPDATE entry)")
    ap.add_argument("--actor", default="Autopilot")
    ap.add_argument("--actual_outcome", required=True)
    ap.add_argument("--status", default="CLOSED", choices=["ACTIVE", "CLOSED", "PAUSED"])
    ap.add_argument("--evidence", default="")
    args = ap.parse_args()

    ledger = Path(args.ledger)
    ledger.parent.mkdir(parents=True, exist_ok=True)

    update = {
        "id": f"{args.id}::UPDATE",
        "timestamp": iso_now(),
        "actor": args.actor,
        "decision": f"UPDATE {args.id}",
        "risk_level": "LOW",
        "status": args.status,
        "actual_outcome": args.actual_outcome,
        "evidence": [e.strip() for e in args.evidence.split(",") if e.strip()],
        "links": [],
        "tags": ["update"],
    }

    with ledger.open("a", encoding="utf-8") as f:
        f.write(json.dumps(update, ensure_ascii=False) + "\n")

    print(update["id"])


if __name__ == "__main__":
    main()
