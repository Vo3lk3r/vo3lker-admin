#!/usr/bin/env python3
"""Generate a markdown disaster recovery report from SSOT definitions."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    src = root / "docs/ssot/disaster_recovery_2026.yml"
    dst = root / "output/audit/disaster_recovery_report_2026.md"
    dst.parent.mkdir(parents=True, exist_ok=True)

    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    targets = data.get("targets", {})
    scope = data.get("scope", [])
    drills = data.get("drills", {})

    lines = [
        "# Disaster Recovery Report 2026",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Targets",
        f"- rto_minutes: {targets.get('rto_minutes')}",
        f"- rpo_minutes: {targets.get('rpo_minutes')}",
        "",
        "## Scope",
    ]
    for item in scope:
        lines.append(f"- {item}")

    lines.extend(
        [
            "",
            "## Drill Program",
            f"- cadence: {drills.get('cadence')}",
            f"- evidence_required: {drills.get('evidence_required')}",
            f"- report_location: {drills.get('report_location')}",
        ]
    )

    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: wrote {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
