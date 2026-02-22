#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path


def count_open_c(queue_path: Path) -> int:
    if not queue_path.exists():
        return 0
    c = 0
    for line in queue_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        if obj.get("risk_class") == "C" and obj.get("status", "OPEN") == "OPEN":
            c += 1
    return c


def parse_audit(audit_path: Path):
    # very small heuristic: count classes in recent lines
    if not audit_path.exists():
        return {"A": 0, "B": 0, "C": 0, "last_error": "-", "last_snapshot": "-"}
    lines = audit_path.read_text(encoding="utf-8", errors="ignore").splitlines()[-500:]
    counts = {"A": 0, "B": 0, "C": 0}
    last_error = "-"
    last_snapshot = "-"
    for ln in lines:
        if "CLASS=A" in ln:
            counts["A"] += 1
        if "CLASS=B" in ln:
            counts["B"] += 1
        if "CLASS=C" in ln:
            counts["C"] += 1
        if "ERROR=" in ln:
            last_error = ln.split("ERROR=", 1)[-1].strip()[:60]
        if "SNAPSHOT=" in ln:
            last_snapshot = ln.split("SNAPSHOT=", 1)[-1].strip()[:60]
    return {**counts, "last_error": last_error, "last_snapshot": last_snapshot}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", default="governance/decision_queue.jsonl")
    ap.add_argument("--audit", default="logs/audit.log")
    args = ap.parse_args()

    open_c = count_open_c(Path(args.queue))
    aud = parse_audit(Path(args.audit))
    total = aud["A"] + aud["B"] + aud["C"]
    autonomy = ((aud["A"] + aud["B"]) / total) if total else 1.0
    print(
        f"STATUS | autonomy={autonomy:.0%} | openC={open_c} | lastErr={aud['last_error']} | lastSnap={aud['last_snapshot']}"
    )


if __name__ == "__main__":
    main()
