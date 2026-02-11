from __future__ import annotations

import argparse
import csv
from datetime import date, timedelta
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate 7-day content calendar from topic queue")
    parser.add_argument("--topics", type=str, default="input/topics.txt")
    parser.add_argument("--out", type=str, default="output/autopilot/content_calendar.csv")
    parser.add_argument("--days", type=int, default=7)
    args = parser.parse_args()

    root = _repo_root()
    topics = [line.strip() for line in (root / args.topics).read_text(encoding="utf-8").splitlines() if line.strip()]
    styles = ["tech_authority", "mystery_shock", "urban_impact", "spiritual_deep"]
    start = date.today()

    rows = []
    for i in range(max(1, args.days)):
        topic = topics[i % len(topics)] if topics else f"Fallback Topic {i+1}"
        style = styles[i % len(styles)]
        rows.append(
            {
                "date": (start + timedelta(days=i)).isoformat(),
                "topic": topic,
                "style": style,
                "status": "planned",
            }
        )

    out_path = root / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "topic", "style", "status"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"content_calendar={out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
