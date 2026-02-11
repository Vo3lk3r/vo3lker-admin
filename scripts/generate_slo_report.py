#!/usr/bin/env python3
"""Generate a markdown SLO report from SSOT definitions."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    src = root / "docs/ssot/observability_slo_2026.yml"
    dst = root / "output/audit/slo_report_2026.md"
    dst.parent.mkdir(parents=True, exist_ok=True)

    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    slos = data.get("slos", [])
    thresholds = ((data.get("error_budget") or {}).get("thresholds")) or []
    runbooks = data.get("runbooks", [])

    lines = [
        "# SLO Report 2026",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## SLOs",
    ]
    for item in slos:
        lines.append(
            f"- `{item.get('service')}` `{item.get('sli')}` target `{item.get('target')}` window `{item.get('window')}`"
        )

    lines.extend(["", "## Error Budget Thresholds"])
    for item in thresholds:
        lines.append(
            f"- severity `{item.get('severity')}` burn-rate `{item.get('burn_rate')}` lookback `{item.get('lookback')}`"
        )

    lines.extend(["", "## Runbooks"])
    for item in runbooks:
        lines.append(f"- `{item.get('id')}` {item.get('name')}: `{item.get('location')}`")

    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: wrote {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
