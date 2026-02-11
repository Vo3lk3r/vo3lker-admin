#!/usr/bin/env python3
"""Generate a markdown access governance report from SSOT definitions."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    src = root / "docs/ssot/access_governance_2026.yml"
    dst = root / "output/audit/access_governance_report_2026.md"
    dst.parent.mkdir(parents=True, exist_ok=True)

    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    access_model = data.get("access_model", {})
    controls = data.get("controls", {})

    lines = [
        "# Access Governance Report 2026",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Access Model",
    ]
    for key, value in access_model.items():
        lines.append(f"- {key}: {value}")

    lines.extend(["", "## Controls"])
    for key, value in controls.items():
        lines.append(f"- {key}: {value}")

    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: wrote {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
