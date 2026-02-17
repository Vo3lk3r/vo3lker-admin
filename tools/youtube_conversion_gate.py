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


def _build(report: dict, min_ready: int, min_events: int, min_sales: int) -> dict:
    readiness = int(report.get("conversion_readiness", 0))
    events_total = int(report.get("events_total", 0))
    sales = int(report.get("sales", 0))
    actions = list(report.get("actions", []))[:10]
    blockers = list(report.get("blockers", []))[:10]
    failed = []
    if readiness < min_ready:
        failed.append("readiness_below_threshold")
    if events_total < min_events:
        failed.append("events_below_threshold")
    if sales < min_sales:
        failed.append("sales_below_threshold")
    ok = len(failed) == 0
    return {
        "ok": ok,
        "decision": "pass" if ok else "fail",
        "conversion_readiness": readiness,
        "events_total": events_total,
        "sales": sales,
        "thresholds": {"min_ready": min_ready, "min_events": min_events, "min_sales": min_sales},
        "failed_checks": failed,
        "actions": actions,
        "blockers": blockers,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Hard gate for conversion readiness before scaling.")
    parser.add_argument("--report", default="output/autopilot/conversion_report.json")
    parser.add_argument("--min-ready", type=int, default=85)
    parser.add_argument("--min-events", type=int, default=8)
    parser.add_argument("--min-sales", type=int, default=2)
    parser.add_argument("--json-out", default="output/autopilot/conversion_gate.json")
    parser.add_argument("--md-out", default="output/autopilot/conversion_gate.md")
    args = parser.parse_args()

    root = _repo_root()
    report = _load(root / args.report)
    payload = _build(report, args.min_ready, args.min_events, args.min_sales)

    json_path = root / args.json_out
    md_path = root / args.md_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        "# Conversion Gate",
        "",
        f"- decision: {payload['decision']}",
        f"- conversion_readiness: {payload['conversion_readiness']}",
        f"- events_total: {payload['events_total']}",
        f"- sales: {payload['sales']}",
        f"- thresholds: ready={args.min_ready}, events={args.min_events}, sales={args.min_sales}",
        f"- failed_checks: {', '.join(payload['failed_checks'])}",
        "",
        "## Actions",
    ]
    for action in payload["actions"]:
        lines.append(f"- {action}")
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
