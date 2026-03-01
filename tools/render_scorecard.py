#!/usr/bin/env python3
"""Render markdown scorecard from weekly KPI snapshot."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="reports/kpi_snapshot_weekly.json")
    parser.add_argument("--out", default="reports/weekly_scorecard.md")
    args = parser.parse_args()

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    kpis = data.get("kpis", [])

    lines = [
        "# Weekly Scorecard",
        f"Zeitraum: {data.get('period_start')} bis {data.get('period_end')}",
        f"Generiert: {data.get('generated_at_utc')}",
        "",
        "| KPI | Ziel | Ist | Status | Owner |",
        "|---|---:|---:|---|---|"
    ]

    for k in kpis:
        lines.append(
            f"| {k.get('kpi_name')} | {k.get('target')} | {k.get('value')} | {k.get('status')} | {k.get('owner')} |"
        )

    lines.extend(["", "## Top Actions", "1. ", "2. ", "3. "])
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
