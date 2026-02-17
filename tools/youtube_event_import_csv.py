from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Import conversion events from CSV into conversion_events.jsonl.")
    parser.add_argument("--csv", required=True, help="CSV path (inside repo).")
    parser.add_argument("--out", default="output/autopilot/conversion_events.jsonl")
    args = parser.parse_args()

    root = _repo_root()
    csv_path = (root / args.csv).resolve()
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")
    if root not in csv_path.parents and csv_path != root:
        raise ValueError(f"CSV must be inside repo: {root}")

    out_path = root / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)

    added = 0
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            run_id = str(row.get("run_id", "")).strip()
            event = str(row.get("event", "")).strip().lower()
            if not run_id or event not in {"click", "lead", "sale"}:
                continue
            try:
                value = float(row.get("value", "0") or 0.0)
            except Exception:
                value = 0.0
            record = {
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "run_id": run_id,
                "event": event,
                "value": value,
                "source": str(row.get("source", "import_csv")).strip() or "import_csv",
                "data_quality_tier": str(row.get("data_quality_tier", "imported")).strip().lower() or "imported",
                "note": str(row.get("note", "")).strip(),
            }
            with out_path.open("a", encoding="utf-8") as out:
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
            added += 1

    print(json.dumps({"ok": True, "added": added, "path": str(out_path.relative_to(root))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
