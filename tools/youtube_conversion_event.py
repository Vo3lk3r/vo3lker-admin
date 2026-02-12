from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Append conversion event for YouTube runs.")
    parser.add_argument("--run-id", required=True, help="Pipeline run_id (e.g. 20260212_160705)")
    parser.add_argument("--event", required=True, choices=["click", "lead", "sale"])
    parser.add_argument("--value", type=float, default=0.0, help="Optional monetary value (for sale)")
    parser.add_argument("--source", default="description", help="Event source: description/comment_pin/etc.")
    parser.add_argument(
        "--tier",
        default="live",
        choices=["live", "imported", "synthetic"],
        help="Data quality tier for attribution decisions.",
    )
    parser.add_argument("--note", default="", help="Optional free text note")
    parser.add_argument("--out", default="output/autopilot/conversion_events.jsonl")
    args = parser.parse_args()

    root = _repo_root()
    out_path = root / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)

    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": args.run_id.strip(),
        "event": args.event,
        "value": float(args.value),
        "source": args.source.strip(),
        "data_quality_tier": args.tier,
        "note": args.note.strip(),
    }
    with out_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(
        json.dumps({"ok": True, "path": str(out_path.relative_to(root)), "event": record["event"]}, ensure_ascii=False)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
