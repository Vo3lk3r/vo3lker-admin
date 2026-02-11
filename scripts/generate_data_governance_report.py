#!/usr/bin/env python3
"""Generate a markdown data governance report from SSOT definitions."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    src = root / "docs/ssot/data_governance_2026.yml"
    dst = root / "output/audit/data_governance_report_2026.md"
    dst.parent.mkdir(parents=True, exist_ok=True)

    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    classes = data.get("classification", [])
    retention = data.get("retention", [])
    deletion_sla = data.get("deletion_sla", {})
    gates = data.get("quality_gates", {})

    lines = [
        "# Data Governance Report 2026",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Classification",
    ]
    for row in classes:
        lines.append(f"- `{row.get('class')}` examples: {', '.join(row.get('examples', []))}")

    lines.extend(["", "## Retention"])
    for row in retention:
        lines.append(
            f"- `{row.get('dataset')}` retention `{row.get('period_days')}d` legal_hold `{row.get('legal_hold_supported')}`"
        )

    lines.extend(["", "## Deletion SLA"])
    lines.append(
        f"- request_types: {', '.join(deletion_sla.get('request_types', []))}; completion_days: {deletion_sla.get('completion_days')}"
    )

    lines.extend(["", "## Quality Gates"])
    for k, v in gates.items():
        lines.append(f"- `{k}`: `{v}`")

    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: wrote {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
