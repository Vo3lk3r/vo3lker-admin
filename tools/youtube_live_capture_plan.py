from __future__ import annotations

import argparse
import json
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _build(
    publish_readiness: dict,
    conversion_live: dict,
    min_live_events: int = 10,
    min_live_sales: int = 1,
    limit_runs: int = 3,
) -> dict:
    live_events = int(conversion_live.get("events_total", 0))
    live_sales = int(conversion_live.get("sales", 0))
    need_events = max(0, int(min_live_events) - live_events)
    need_sales = max(0, int(min_live_sales) - live_sales)
    candidates = list(publish_readiness.get("top_live_ready_runs", []))[: max(1, int(limit_runs))]
    if not candidates:
        candidates = list(publish_readiness.get("top_ready_runs", []))[: max(1, int(limit_runs))]

    commands: list[str] = []
    for run_id in candidates:
        rid = str(run_id).strip()
        if not rid:
            continue
        commands.append(
            f".\\.venv\\Scripts\\python.exe tools/youtube_live_event_capture.py --run-id {rid} --event click --source description"
        )
        commands.append(
            f".\\.venv\\Scripts\\python.exe tools/youtube_live_event_capture.py --run-id {rid} --event lead --source description"
        )
        commands.append(
            f".\\.venv\\Scripts\\python.exe tools/youtube_live_event_capture.py --run-id {rid} --event sale --value 39 --source description"
        )

    status = "ready_for_scaling" if (need_events == 0 and need_sales == 0) else "collect_live_signal"
    return {
        "status": status,
        "live_events_current": live_events,
        "live_sales_current": live_sales,
        "need_events": need_events,
        "need_sales": need_sales,
        "target_min_live_events": int(min_live_events),
        "target_min_live_sales": int(min_live_sales),
        "candidate_runs": candidates,
        "commands": commands[:12],
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = [
        "# Live Capture Plan",
        "",
        f"- status: {payload.get('status')}",
        f"- live_events_current: {payload.get('live_events_current')}",
        f"- live_sales_current: {payload.get('live_sales_current')}",
        f"- need_events: {payload.get('need_events')}",
        f"- need_sales: {payload.get('need_sales')}",
        "",
        "## Candidate Runs",
    ]
    for run_id in payload.get("candidate_runs", []):
        lines.append(f"- {run_id}")
    lines.extend(["", "## Commands"])
    for cmd in payload.get("commands", []):
        lines.append(f"```powershell\n{cmd}\n```")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate actionable command plan for live signal capture.")
    parser.add_argument("--publish-readiness", default="output/autopilot/publish_readiness.json")
    parser.add_argument("--conversion-live", default="output/autopilot/conversion_report_live.json")
    parser.add_argument("--min-live-events", type=int, default=10)
    parser.add_argument("--min-live-sales", type=int, default=1)
    parser.add_argument("--limit-runs", type=int, default=3)
    parser.add_argument("--json-out", default="output/autopilot/live_capture_plan.json")
    parser.add_argument("--md-out", default="output/autopilot/live_capture_plan.md")
    args = parser.parse_args()

    root = _repo_root()
    payload = _build(
        publish_readiness=_load(root / args.publish_readiness),
        conversion_live=_load(root / args.conversion_live),
        min_live_events=args.min_live_events,
        min_live_sales=args.min_live_sales,
        limit_runs=args.limit_runs,
    )
    json_out = root / args.json_out
    md_out = root / args.md_out
    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(md_out, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
