from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except Exception:
            continue
    return out


def _iso_week_key(ts: str) -> str:
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        y, w, _ = dt.isocalendar()
        return f"{y:04d}-W{w:02d}"
    except Exception:
        now = datetime.now()
        y, w, _ = now.isocalendar()
        return f"{y:04d}-W{w:02d}"


def _build(current: dict, history: list[dict], now: datetime, run_id: str) -> tuple[dict, dict]:
    curr_publish = float((current.get("current_thresholds") or {}).get("publish_ready_rate", 0.0))
    curr_live = float((current.get("current_thresholds") or {}).get("live_ready_rate", 0.0))
    curr_decision = str(current.get("decision", "")).strip()
    curr_reason = str(current.get("reason", "")).strip()
    week_key = f"{now.isocalendar().year:04d}-W{now.isocalendar().week:02d}"

    previous = None
    for item in reversed(history):
        ts = str(item.get("timestamp_utc", "")).strip()
        if _iso_week_key(ts) != week_key:
            previous = item
            break

    prev_publish = float((previous or {}).get("publish_ready_rate", curr_publish))
    prev_live = float((previous or {}).get("live_ready_rate", curr_live))

    delta_publish = round(curr_publish - prev_publish, 3)
    delta_live = round(curr_live - prev_live, 3)

    decision = "hold_thresholds"
    if curr_decision == "escalate_next_week":
        decision = "raise_next_week_thresholds"
    elif curr_reason == "blindspot_blocks_scale":
        decision = "hold_until_blindspot_clears"

    payload = {
        "decision": decision,
        "current_week": week_key,
        "current_thresholds": {
            "publish_ready_rate": round(curr_publish, 3),
            "live_ready_rate": round(curr_live, 3),
        },
        "previous_week_thresholds": {
            "publish_ready_rate": round(prev_publish, 3),
            "live_ready_rate": round(prev_live, 3),
        },
        "delta_vs_previous_week": {
            "publish_ready_rate": delta_publish,
            "live_ready_rate": delta_live,
        },
        "source_gate_escalation_decision": curr_decision,
        "source_gate_escalation_reason": curr_reason,
    }

    snapshot = {
        "timestamp_utc": now.isoformat(),
        "run_id": run_id,
        "week_key": week_key,
        "publish_ready_rate": round(curr_publish, 3),
        "live_ready_rate": round(curr_live, 3),
        "gate_decision": curr_decision,
        "gate_reason": curr_reason,
    }
    return payload, snapshot


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Gate Weekly Delta",
        "",
        f"- decision: {payload.get('decision')}",
        f"- current_week: {payload.get('current_week')}",
        f"- current publish/live: {payload.get('current_thresholds', {}).get('publish_ready_rate')}/{payload.get('current_thresholds', {}).get('live_ready_rate')}",
        f"- previous publish/live: {payload.get('previous_week_thresholds', {}).get('publish_ready_rate')}/{payload.get('previous_week_thresholds', {}).get('live_ready_rate')}",
        f"- delta publish/live: {payload.get('delta_vs_previous_week', {}).get('publish_ready_rate')}/{payload.get('delta_vs_previous_week', {}).get('live_ready_rate')}",
        f"- source decision: {payload.get('source_gate_escalation_decision')}",
        f"- source reason: {payload.get('source_gate_escalation_reason')}",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build weekly gate threshold delta report and history.")
    parser.add_argument("--report", default="output/autopilot/gate_escalation_report.json")
    parser.add_argument("--history", default="output/autopilot/gate_escalation_history.jsonl")
    parser.add_argument("--run-id", default="")
    parser.add_argument("--json-out", default="output/autopilot/gate_weekly_delta.json")
    parser.add_argument("--md-out", default="output/autopilot/gate_weekly_delta.md")
    args = parser.parse_args()

    root = _repo_root()
    report = _load_json(root / args.report)
    history_path = root / args.history
    history = _load_jsonl(history_path)
    now = datetime.now()
    run_id = str(args.run_id or "")

    payload, snapshot = _build(report, history, now=now, run_id=run_id)

    history_path.parent.mkdir(parents=True, exist_ok=True)
    with history_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(snapshot, ensure_ascii=False) + "\n")

    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_path, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
