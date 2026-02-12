from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _resolve_run(root: Path, run_id: str) -> Path | None:
    primary = root / "dist" / run_id / "run_manifest.json"
    if primary.exists():
        return primary
    quarantine = root / "dist" / "_quarantine" / run_id / "run_manifest.json"
    if quarantine.exists():
        return quarantine
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture verified live conversion events with run-id validation.")
    parser.add_argument("--run-id", required=True, help="Pipeline run_id, e.g. 20260212_164222")
    parser.add_argument("--event", required=True, choices=["click", "lead", "sale"])
    parser.add_argument("--value", type=float, default=0.0, help="Optional monetary value (for sale)")
    parser.add_argument("--source", default="description", help="Source: description/comment_pin/shopify/etc.")
    parser.add_argument("--note", default="", help="Optional note")
    parser.add_argument("--out", default="output/autopilot/conversion_events.jsonl")
    args = parser.parse_args()

    root = _repo_root()
    run_id = args.run_id.strip()
    manifest = _resolve_run(root, run_id)
    if not manifest:
        print(
            json.dumps(
                {
                    "ok": False,
                    "reason": "run_id_not_found",
                    "run_id": run_id,
                },
                ensure_ascii=False,
            )
        )
        return 1

    out_path = root / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
        "event": args.event,
        "value": float(args.value),
        "source": args.source.strip(),
        "data_quality_tier": "live",
        "note": args.note.strip(),
    }
    with out_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(
        json.dumps(
            {
                "ok": True,
                "run_id": run_id,
                "event": args.event,
                "tier": "live",
                "path": str(out_path.relative_to(root)),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
