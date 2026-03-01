#!/usr/bin/env python3
"""Build weekly KPI snapshot from event data streams."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from statistics import median


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def in_window(ts: str, start: datetime, end: datetime) -> bool:
    cur = parse_ts(ts)
    return start <= cur <= end


def pct(numerator: int, denominator: int) -> float:
    return round((numerator / denominator) * 100, 2) if denominator else 0.0


def level(value: float, target: float, lower_is_better: bool = True) -> str:
    if lower_is_better:
        if value <= target:
            return "green"
        if value <= target * 1.1:
            return "yellow"
        return "red"
    if value >= target:
        return "green"
    if value >= target * 0.9:
        return "yellow"
    return "red"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="reports/data")
    parser.add_argument("--period-start", required=True, help="YYYY-MM-DD")
    parser.add_argument("--period-end", required=True, help="YYYY-MM-DD")
    parser.add_argument("--out", default="reports/kpi_snapshot_weekly.json")
    args = parser.parse_args()

    start = datetime.fromisoformat(args.period_start).replace(tzinfo=timezone.utc)
    end = datetime.fromisoformat(args.period_end + "T23:59:59").astimezone(timezone.utc)
    data_dir = Path(args.data_dir)

    pr_events = [e for e in load_jsonl(data_dir / "pr_events.jsonl") if in_window(e["timestamp_utc"], start, end)]
    ci_events = [e for e in load_jsonl(data_dir / "ci_events.jsonl") if in_window(e["timestamp_utc"], start, end)]
    inc_events = [
        e for e in load_jsonl(data_dir / "incident_events.jsonl") if in_window(e["timestamp_utc"], start, end)
    ]

    lead_times = []
    risk_total = 0
    risk_missing_ledger = 0
    for ev in pr_events:
        if ev.get("merged_at"):
            lead_times.append((parse_ts(ev["merged_at"]) - parse_ts(ev["opened_at"])).total_seconds() / 3600)
        if ev.get("risk_class") in {"MEDIUM", "HIGH"}:
            risk_total += 1
            if not ev.get("ledger_present", False):
                risk_missing_ledger += 1

    diag_times = []
    ci_durations = []
    for ev in ci_events:
        ci_durations.append((parse_ts(ev["ended_at"]) - parse_ts(ev["started_at"])).total_seconds() / 60)
        if ev.get("first_ack_at"):
            diag_times.append((parse_ts(ev["first_ack_at"]) - parse_ts(ev["timestamp_utc"])).total_seconds() / 60)

    mttr_values = []
    for ev in inc_events:
        if ev.get("resolved_at"):
            mttr_values.append((parse_ts(ev["resolved_at"]) - parse_ts(ev["started_at"])).total_seconds() / 3600)

    lead_med = round(median(lead_times), 2) if lead_times else 0.0
    diag_med = round(median(diag_times), 2) if diag_times else 0.0
    ci_med = round(median(ci_durations), 2) if ci_durations else 0.0
    mttr_med = round(median(mttr_values), 2) if mttr_values else 0.0
    risk_without_ledger = pct(risk_missing_ledger, risk_total)

    snapshot = {
        "period_start": args.period_start,
        "period_end": args.period_end,
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "kpis": [
            {
                "kpi_name": "lead_time_hours_median",
                "value": lead_med,
                "target": 24.0,
                "status": level(lead_med, 24.0, True),
                "owner": "Platform"
            },
            {
                "kpi_name": "ci_diagnose_minutes_median",
                "value": diag_med,
                "target": 15.0,
                "status": level(diag_med, 15.0, True),
                "owner": "SRE/Ops"
            },
            {
                "kpi_name": "ci_duration_minutes_median",
                "value": ci_med,
                "target": 20.0,
                "status": level(ci_med, 20.0, True),
                "owner": "Platform"
            },
            {
                "kpi_name": "mttr_hours_median",
                "value": mttr_med,
                "target": 4.0,
                "status": level(mttr_med, 4.0, True),
                "owner": "SRE/Ops"
            },
            {
                "kpi_name": "risk_pr_without_ledger_percent",
                "value": risk_without_ledger,
                "target": 0.0,
                "status": "green" if risk_without_ledger == 0.0 else "red",
                "owner": "Compliance"
            }
        ]
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
