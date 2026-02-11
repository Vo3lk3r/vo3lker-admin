#!/usr/bin/env python3
"""Generate a markdown performance engineering report from SSOT definitions."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    src = root / "docs/ssot/performance_engineering_2026.yml"
    dst = root / "output/audit/performance_engineering_report_2026.md"
    dst.parent.mkdir(parents=True, exist_ok=True)

    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    budgets = data.get("budgets", {})
    program = data.get("test_program", {})
    signals = data.get("signals", [])

    lines = [
        "# Performance Engineering Report 2026",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Budgets",
        f"- workflow_p95_seconds: {budgets.get('workflow_p95_seconds')}",
        f"- setup_check_seconds: {budgets.get('setup_check_seconds')}",
        f"- api_p95_ms: {budgets.get('api_p95_ms')}",
        "",
        "## Test Program",
        f"- smoke: {program.get('smoke')}",
        f"- load: {program.get('load')}",
        f"- soak: {program.get('soak')}",
        f"- regression_gate_enabled: {program.get('regression_gate_enabled')}",
        "",
        "## Signals",
    ]

    for signal in signals:
        lines.append(f"- {signal}")

    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: wrote {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
