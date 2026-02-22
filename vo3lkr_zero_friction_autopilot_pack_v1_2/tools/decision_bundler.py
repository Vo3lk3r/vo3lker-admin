#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path


def load_jsonl(path: Path) -> list[dict]:
    items: list[dict] = []
    if not path.exists():
        return items
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        items.append(json.loads(line))
    return items


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", default="governance/decision_queue.jsonl")
    ap.add_argument("--out", default="BUNDLE.md")
    args = ap.parse_args()

    queue_path = Path(args.queue)
    items = load_jsonl(queue_path)
    open_items = [x for x in items if x.get("status", "OPEN") == "OPEN"]

    now = datetime.now().isoformat(timespec="seconds")
    lines: list[str] = []
    lines.append("# BUNDLE - Offene Entscheidungen (Klasse C)")
    lines.append("")
    lines.append(f"Generiert: {now}")
    lines.append("")

    if not open_items:
        lines.append("Keine offenen C-Entscheidungen.")
    else:
        lines.append(f"Offen: **{len(open_items)}**")
        lines.append("")
        lines.append("## Liste")
        lines.append("")
        for x in open_items:
            lines.append(
                f"- **{x.get('id')}** | Topic: {x.get('topic')} | "
                f"Score: {x.get('risk_score')} | Empfehlung: {x.get('recommended_option')} | "
                f"Summary: {x.get('summary')}"
            )
        lines.append("")
        lines.append("## Naechster Schritt")
        lines.append("")
        lines.append("Sende **OK <ID>** um Empfehlung umzusetzen, oder **STOP**.")

    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
