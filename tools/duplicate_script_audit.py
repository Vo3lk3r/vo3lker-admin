#!/usr/bin/env python3
"""Detect duplicate phase script families for consolidation planning."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path


def phase_key(path: Path) -> str:
    name = path.name
    for token in ("phase10_", "phase11_", "phase12_", "phase13_", "phase14_"):
        name = name.replace(token, "phaseX_")
    return name


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="tools")
    parser.add_argument("--out", default="reports/duplicate_script_audit.json")
    args = parser.parse_args()

    root = Path(args.root)
    buckets: dict[str, list[str]] = defaultdict(list)
    for path in root.glob("phase*.py"):
        buckets[phase_key(path)].append(str(path).replace("\\", "/"))

    duplicates = {k: sorted(v) for k, v in buckets.items() if len(v) > 1}
    report = {
        "duplicate_groups": len(duplicates),
        "groups": duplicates
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
