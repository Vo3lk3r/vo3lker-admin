#!/usr/bin/env python3
"""Generate a markdown API contract governance report from SSOT definitions."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    src = root / "docs/ssot/api_contract_governance_2026.yml"
    dst = root / "output/audit/api_contract_governance_report_2026.md"
    dst.parent.mkdir(parents=True, exist_ok=True)

    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    contracts = data.get("contracts", {})
    checks = data.get("checks", {})

    lines = [
        "# API Contract Governance Report 2026",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Contract Policy",
    ]
    for key, value in contracts.items():
        lines.append(f"- {key}: {value}")

    lines.extend(["", "## Validation Checks"])
    for key, value in checks.items():
        lines.append(f"- {key}: {value}")

    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: wrote {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
