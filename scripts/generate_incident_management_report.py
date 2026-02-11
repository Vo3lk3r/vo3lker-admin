#!/usr/bin/env python3
"""Generate a markdown incident management report from SSOT definitions."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    src = root / "docs/ssot/incident_management_2026.yml"
    dst = root / "output/audit/incident_management_report_2026.md"
    dst.parent.mkdir(parents=True, exist_ok=True)

    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    matrix = data.get("severity_matrix", [])
    process = data.get("process", {})

    lines = [
        "# Incident Management Report 2026",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Severity Matrix",
    ]
    for row in matrix:
        lines.append(
            f"- sev `{row.get('sev')}`: {row.get('definition')} (response_minutes={row.get('response_minutes')})"
        )

    lines.extend(
        [
            "",
            "## Process Controls",
            f"- on_call_rotation: {process.get('on_call_rotation')}",
            f"- postmortem_required_for: {', '.join(process.get('postmortem_required_for', []))}",
            f"- postmortem_sla_days: {process.get('postmortem_sla_days')}",
        ]
    )

    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: wrote {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
