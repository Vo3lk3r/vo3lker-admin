#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import json
import re
from datetime import datetime
from pathlib import Path

ID_RX = re.compile(r"^DEC-\d{4}-\d{2}-\d{2}-\d{3}$")


def iso_now() -> str:
    # local time; timestamp must include offset if caller provides it
    return datetime.now().isoformat(timespec="seconds")


def next_id(ledger: Path, today: str) -> str:
    # DEC-YYYY-MM-DD-### (increment within day)
    n = 0
    if ledger.exists():
        for line in ledger.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            _id = obj.get("id", "")
            if _id.startswith(f"DEC-{today}-"):
                with contextlib.suppress(Exception):
                    n = max(n, int(_id.split("-")[-1]))
    return f"DEC-{today}-{n+1:03d}"


def validate_min(entry: dict) -> None:
    required = ["id", "timestamp", "actor", "decision", "risk_level", "status"]
    missing = [k for k in required if not entry.get(k)]
    if missing:
        raise SystemExit(f"Missing required fields: {', '.join(missing)}")
    if not ID_RX.match(entry["id"]):
        raise SystemExit("Invalid id format. Expected DEC-YYYY-MM-DD-###")
    if entry["risk_level"] not in ("LOW", "MED", "HIGH"):
        raise SystemExit("risk_level must be LOW|MED|HIGH")
    if entry["status"] not in ("ACTIVE", "CLOSED", "PAUSED"):
        raise SystemExit("status must be ACTIVE|CLOSED|PAUSED")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", default="governance/decisions.jsonl")
    ap.add_argument("--actor", default="MetaCodex")
    ap.add_argument("--context", default="")
    ap.add_argument("--decision", required=True)
    ap.add_argument("--risk_level", default="LOW")
    ap.add_argument("--risk_score", type=int, default=None)
    ap.add_argument("--reason", default="")
    ap.add_argument("--expected_outcome", default="")
    ap.add_argument("--review_after", default=None)
    ap.add_argument("--status", default="ACTIVE")
    ap.add_argument("--tags", default="")
    ap.add_argument("--evidence", default="")
    ap.add_argument("--links", default="")
    ap.add_argument("--timestamp", default=None)
    args = ap.parse_args()

    ledger = Path(args.ledger)
    ledger.parent.mkdir(parents=True, exist_ok=True)

    today = datetime.now().strftime("%Y-%m-%d")
    _id = next_id(ledger, today)

    entry = {
        "id": _id,
        "timestamp": args.timestamp or iso_now(),
        "actor": args.actor,
        "context": args.context,
        "decision": args.decision,
        "risk_level": args.risk_level,
        "risk_score": args.risk_score,
        "reason": args.reason,
        "expected_outcome": args.expected_outcome,
        "actual_outcome": None,
        "review_after": args.review_after,
        "status": args.status,
        "tags": [t.strip() for t in args.tags.split(",") if t.strip()],
        "evidence": [e.strip() for e in args.evidence.split(",") if e.strip()],
        "links": [link.strip() for link in args.links.split(",") if link.strip()],
    }

    validate_min(entry)

    with ledger.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    print(entry["id"])


if __name__ == "__main__":
    main()
