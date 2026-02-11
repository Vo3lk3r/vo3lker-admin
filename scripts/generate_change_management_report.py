#!/usr/bin/env python3
"""Generate a markdown change management report from SSOT definitions."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    src = root / "docs/ssot/change_management_2026.yml"
    dst = root / "output/audit/change_management_report_2026.md"
    dst.parent.mkdir(parents=True, exist_ok=True)

    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    policy = data.get("change_policy", {})
    approval = data.get("approval", {})
    guards = data.get("release_guards", [])

    lines = [
        "# Change Management Report 2026",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Policy Controls",
    ]
    for key, value in policy.items():
        lines.append(f"- {key}: {value}")

    lines.extend(["", "## Approval Requirements"])
    for key, value in approval.items():
        lines.append(f"- {key}: {value}")

    lines.extend(["", "## Release Guards"])
    for guard in guards:
        lines.append(f"- {guard}")

    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: wrote {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
