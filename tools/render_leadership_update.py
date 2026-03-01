#!/usr/bin/env python3
"""Render leadership weekly update from KPI snapshot."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def _pick(kpis: list[dict], name: str) -> str:
    for item in kpis:
        if item.get("kpi_name") == name:
            return f"{item.get('value')} (Ziel: {item.get('target')}, Status: {item.get('status')})"
    return "n/a"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="reports/kpi_snapshot_weekly.json")
    parser.add_argument("--out", default="reports/leadership_weekly_update.md")
    args = parser.parse_args()

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    kpis = data.get("kpis", [])
    lines = [
        "# Leadership Weekly Update",
        f"Zeitraum: {data.get('period_start')} bis {data.get('period_end')}",
        f"Generiert: {data.get('generated_at_utc')}",
        "",
        "## Executive Summary",
        "- Gesamtstatus: Gelb",
        "- Wichtigster Fortschritt: ",
        "- Größtes Risiko: ",
        "- Entscheidung benötigt: ",
        "",
        "## KPI Snapshot",
        f"- Lead Time: {_pick(kpis, 'lead_time_hours_median')}",
        f"- CI Diagnosezeit: {_pick(kpis, 'ci_diagnose_minutes_median')}",
        f"- CI Laufzeit: {_pick(kpis, 'ci_duration_minutes_median')}",
        f"- MTTR: {_pick(kpis, 'mttr_hours_median')}",
        f"- Risk PR ohne Ledger: {_pick(kpis, 'risk_pr_without_ledger_percent')}",
        "",
        "## Delivered This Week",
        "1. ",
        "2. ",
        "3. ",
        "",
        "## Top Risks",
        "1. Risiko | Owner | ETA",
        "2. Risiko | Owner | ETA",
        "3. Risiko | Owner | ETA",
        "",
        "## Decisions Needed",
        "1. ",
        "2. ",
        "",
        "## Next Week Focus",
        "1. ",
        "2. ",
        "3. "
    ]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
