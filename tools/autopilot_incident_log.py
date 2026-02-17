from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def _load(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Append incident log from summary status.")
    parser.add_argument("--summary", default="output/autopilot/master/latest.json")
    parser.add_argument("--jsonl-out", default="output/autopilot/incidents.jsonl")
    parser.add_argument("--json-out", default="output/autopilot/incidents_latest.json")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    summary = _load(root / args.summary)
    if not summary:
        print(json.dumps({"status": "skip", "reason": "missing_summary"}, ensure_ascii=False))
        return 0

    status = str(summary.get("status", "unknown"))
    failed_steps = [s.get("name") for s in summary.get("steps", []) if s.get("status") != "ok"]
    severity = "high" if status != "ok" else "info"
    event = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "run_id": summary.get("run_id", "n/a"),
        "mode": summary.get("mode", "unknown"),
        "status": status,
        "severity": severity,
        "failed_steps": failed_steps,
        "recommendation": summary.get("recommendation", "inspect_latest_summary"),
    }

    jsonl = root / args.jsonl_out
    jsonl.parent.mkdir(parents=True, exist_ok=True)
    with jsonl.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + "\n")

    latest = root / args.json_out
    latest.write_text(json.dumps(event, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"status": "ok", "event": event}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
