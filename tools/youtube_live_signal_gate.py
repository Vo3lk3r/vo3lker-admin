from __future__ import annotations

import argparse
import json
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate if live conversion signal is strong enough for scaling.")
    parser.add_argument("--report", default="output/autopilot/conversion_report_live.json")
    parser.add_argument("--min-live-events", type=int, default=10)
    parser.add_argument("--min-live-sales", type=int, default=1)
    parser.add_argument("--json-out", default="output/autopilot/live_signal_gate.json")
    args = parser.parse_args()

    root = _repo_root()
    report_path = root / args.report
    if not report_path.exists():
        payload = {"ok": False, "reason": "report_missing", "report": str(report_path)}
    else:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        live_events = int(report.get("events_total", 0))
        sales = int(report.get("sales", 0))
        ok = live_events >= int(args.min_live_events) and sales >= int(args.min_live_sales)
        payload = {
            "ok": ok,
            "live_events": live_events,
            "sales": sales,
            "min_live_events": int(args.min_live_events),
            "min_live_sales": int(args.min_live_sales),
            "decision": "scale_allowed" if ok else "insufficient_live_signal",
        }

    out_path = root / args.json_out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
