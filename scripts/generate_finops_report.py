#!/usr/bin/env python3
"""Generate a markdown FinOps report from SSOT definitions."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    src = root / "docs/ssot/finops_2026.yml"
    dst = root / "output/audit/finops_report_2026.md"
    dst.parent.mkdir(parents=True, exist_ok=True)

    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    controls = data.get("budget_controls", {})
    views = data.get("cost_views", {})
    optimization = data.get("optimization", {})

    lines = [
        "# FinOps Report 2026",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Budget Controls",
    ]
    for key, value in controls.items():
        lines.append(f"- {key}: {value}")

    lines.extend(["", "## Cost Views"])
    for key, value in views.items():
        if isinstance(value, list):
            lines.append(f"- {key}: {', '.join(value)}")
        else:
            lines.append(f"- {key}: {value}")

    lines.extend(["", "## Optimization"])
    for key, value in optimization.items():
        lines.append(f"- {key}: {value}")

    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: wrote {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
