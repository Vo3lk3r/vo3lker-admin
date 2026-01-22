from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_date() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Track performance history")
    parser.add_argument("--summary", required=True, help="Path to PERFORMANCE_SUMMARY.json")
    parser.add_argument("--history", required=True, help="Path to performance_history.json")
    args = parser.parse_args()

    summary_path = Path(args.summary)
    history_path = Path(args.history)

    if not summary_path.exists():
        print(f"Error: Summary file not found: {summary_path}")
        return 1

    try:
        summary = load_json(summary_path)
        metrics = summary.get("metrics", {})

        # Create history entry
        entry = {"timestamp": summary.get("generated_at", utc_date()), "metrics": metrics}

        # Load existing history
        history_data = {"runs": []}
        if history_path.exists():
            history_data = load_json(history_path)

        # Append new entry
        history_data["runs"].append(entry)

        # Keep only last 30 runs (optional, but good practice)
        if len(history_data["runs"]) > 30:
            history_data["runs"] = history_data["runs"][-30:]

        write_json(history_path, history_data)
        print(f"Appended performance metrics to {history_path}")
        return 0

    except Exception as e:
        print(f"Error updating history: {e}")
        return 1


if __name__ == "__main__":
    import sys

    sys.exit(main())
