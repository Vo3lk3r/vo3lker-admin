#!/usr/bin/env python3
"""Generate a markdown secrets hygiene report from SSOT definitions."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    src = root / "docs/ssot/secrets_lifecycle_2026.yml"
    dst = root / "output/audit/secrets_hygiene_report_2026.md"
    dst.parent.mkdir(parents=True, exist_ok=True)

    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    rotation = data.get("rotation", {})
    controls = data.get("controls", [])

    lines = [
        "# Secrets Hygiene Report 2026",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Rotation Policy",
        f"- standard_days: {rotation.get('standard_days')}",
        f"- high_risk_days: {rotation.get('high_risk_days')}",
        f"- emergency_rotation_supported: {rotation.get('emergency_rotation_supported')}",
        "",
        "## Controls",
    ]

    for item in controls:
        lines.append(f"- `{item.get('id')}` {item.get('name')} (trigger: {item.get('trigger')})")

    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: wrote {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
