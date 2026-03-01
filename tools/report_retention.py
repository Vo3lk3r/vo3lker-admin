#!/usr/bin/env python3
"""Archive/cleanup old reports under reports/weekly."""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path


def parse_date_folder(name: str) -> datetime | None:
    try:
        return datetime.strptime(name, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="reports/weekly")
    parser.add_argument("--keep-days", type=int, default=30)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    root = Path(args.root)
    if not root.exists():
        print(f"[OK] no directory to clean: {root}")
        return 0

    cutoff = datetime.now(timezone.utc) - timedelta(days=args.keep_days)
    removed = 0
    for child in root.iterdir():
        if not child.is_dir():
            continue
        dt = parse_date_folder(child.name)
        if dt is None or dt >= cutoff:
            continue
        print(f"remove {child}")
        removed += 1
        if not args.dry_run:
            for item in sorted(child.rglob("*"), reverse=True):
                if item.is_file():
                    item.unlink()
                elif item.is_dir():
                    item.rmdir()
            child.rmdir()

    print(f"[OK] removed={removed} keep_days={args.keep_days} dry_run={args.dry_run}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
