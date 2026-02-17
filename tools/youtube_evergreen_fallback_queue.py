from __future__ import annotations

import argparse
import json
from pathlib import Path

FALLBACK_TOPICS = [
    "3 KI-Fehler, die jede Woche Zeit vernichten und wie du sie stoppst",
    "Warum 80 Prozent der Automationen scheitern und wie du es robust baust",
    "Die 5-Minuten-Checkliste vor jedem Publish fuer mehr Qualitaet",
    "Vom Chaos zur Pipeline: Ein System fuer konstante Output-Qualitaet",
    "So priorisierst du Aufgaben, wenn alles dringend wirkt",
    "Wie du mit kleinen Workflows mehr Umsatz aus bestehendem Content holst",
]


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _build(limit: int) -> dict:
    rows = [
        {"slot": i + 1, "topic": topic, "priority": "fallback"}
        for i, topic in enumerate(FALLBACK_TOPICS[: max(1, limit)])
    ]
    return {
        "count": len(rows),
        "rows": rows,
        "actions": ["feed_queue_when_batch_blocks", "rotate_fallback_topics_weekly"],
    }


def _write_md(path: Path, payload: dict) -> None:
    lines = ["# Evergreen Fallback Queue", "", f"- count: {payload.get('count', 0)}", "", "## Queue"]
    for row in payload.get("rows", []):
        lines.append(f"- {row['slot']}. {row['topic']}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build evergreen fallback topic queue for blocked batch runs.")
    parser.add_argument("--limit", type=int, default=6)
    parser.add_argument("--topics-out", default="input/topics_fallback.txt")
    parser.add_argument("--json-out", default="output/autopilot/evergreen_fallback_queue.json")
    parser.add_argument("--md-out", default="output/autopilot/evergreen_fallback_queue.md")
    args = parser.parse_args()
    root = _repo_root()
    payload = _build(args.limit)
    topic_path = root / args.topics_out
    topic_path.parent.mkdir(parents=True, exist_ok=True)
    topic_path.write_text("\n".join(row["topic"] for row in payload["rows"]), encoding="utf-8")
    jp = root / args.json_out
    mp = root / args.md_out
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_md(mp, payload)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
