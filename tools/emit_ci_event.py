#!/usr/bin/env python3
"""Emit CI run events in JSONL format for KPI aggregation."""

from __future__ import annotations

import argparse
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--event-type", default="ci_run")
    parser.add_argument("--workflow-name", default=os.getenv("GITHUB_WORKFLOW", "unknown"))
    parser.add_argument("--run-id", default=os.getenv("GITHUB_RUN_ID", "local"))
    parser.add_argument("--repo", default=os.getenv("GITHUB_REPOSITORY", "local/repo"))
    parser.add_argument("--branch", default=os.getenv("GITHUB_REF_NAME", "local"))
    parser.add_argument("--commit-sha", default=os.getenv("GITHUB_SHA", "0000000"))
    parser.add_argument("--owner", default="Platform")
    parser.add_argument("--status", default="ok", choices=["ok", "warn", "fail"])
    parser.add_argument("--conclusion", default="success", choices=["success", "failure", "cancelled", "timed_out"])
    parser.add_argument("--output", default="reports/data/ci_events.jsonl")
    args = parser.parse_args()

    ts = now_iso()
    event = {
        "event_id": str(uuid.uuid4()),
        "event_type": args.event_type,
        "timestamp_utc": ts,
        "repo": args.repo,
        "branch": args.branch,
        "commit_sha": args.commit_sha,
        "owner": args.owner,
        "status": args.status,
        "source": "emit_ci_event.py",
        "workflow_name": args.workflow_name,
        "run_id": str(args.run_id),
        "started_at": ts,
        "ended_at": ts,
        "first_ack_at": ts,
        "conclusion": args.conclusion,
    }

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event) + "\n")
    print(f"appended {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
