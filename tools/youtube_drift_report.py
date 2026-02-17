from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception:
        return None


def _load_runs(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if isinstance(row, dict):
                rows.append(row)
        except Exception:
            continue
    return rows


def _metrics(rows: list[dict]) -> dict:
    if not rows:
        return {"runs": 0, "fail_rate": 0.0, "avg_failed_steps": 0.0}
    runs = len(rows)
    fails = sum(1 for r in rows if str(r.get("status")) != "ok")
    failed_steps = [int(r.get("failed_steps", 0) or 0) for r in rows]
    return {
        "runs": runs,
        "fail_rate": round(fails / runs, 3),
        "avg_failed_steps": round(sum(failed_steps) / runs, 3),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate drift report over master runs.")
    parser.add_argument("--history", default="output/autopilot/master_runs.jsonl")
    parser.add_argument("--json-out", default="output/autopilot/drift_report.json")
    parser.add_argument("--md-out", default="output/autopilot/drift_report.md")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    rows = _load_runs(root / args.history)
    now = datetime.now(timezone.utc)
    current_since = now - timedelta(days=7)
    previous_since = now - timedelta(days=14)

    current = []
    previous = []
    for r in rows:
        dt = _parse_dt(r.get("started_at"))
        if not dt:
            continue
        if dt >= current_since:
            current.append(r)
        elif dt >= previous_since:
            previous.append(r)

    cur_m = _metrics(current)
    prev_m = _metrics(previous)
    delta_fail_rate = round(cur_m["fail_rate"] - prev_m["fail_rate"], 3)
    delta_failed_steps = round(cur_m["avg_failed_steps"] - prev_m["avg_failed_steps"], 3)

    alerts = []
    if delta_fail_rate > 0.15:
        alerts.append("fail_rate_drift_up")
    if delta_failed_steps > 0.75:
        alerts.append("failed_steps_drift_up")
    decision = "alert" if alerts else "stable"

    payload = {
        "decision": decision,
        "alerts": alerts,
        "current_7d": cur_m,
        "previous_7d": prev_m,
        "delta": {
            "fail_rate": delta_fail_rate,
            "avg_failed_steps": delta_failed_steps,
        },
    }

    j = root / args.json_out
    j.parent.mkdir(parents=True, exist_ok=True)
    j.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    md = root / args.md_out
    md.write_text(
        "\n".join(
            [
                "# Drift Report",
                f"- decision: {decision}",
                f"- alerts: {', '.join(alerts) if alerts else 'none'}",
                f"- current_7d runs/fail_rate/avg_failed_steps: {cur_m['runs']}/{cur_m['fail_rate']}/{cur_m['avg_failed_steps']}",
                f"- previous_7d runs/fail_rate/avg_failed_steps: {prev_m['runs']}/{prev_m['fail_rate']}/{prev_m['avg_failed_steps']}",
                f"- delta fail_rate: {delta_fail_rate}",
                f"- delta avg_failed_steps: {delta_failed_steps}",
            ]
        ),
        encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
