#!/usr/bin/env python3
"""Validate CI gate matrix contract."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REQUIRED_CHECKS = {
    "quality-gate",
    "secret-scan",
    "decision-ledger-guard",
    "docs-drift-check",
    "test-impact-or-full-test",
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--matrix", default="config/ci_gate_matrix.json")
    args = parser.parse_args()

    path = Path(args.matrix)
    if not path.exists():
        print(f"[FAIL] missing matrix file: {path}")
        return 2

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"[FAIL] invalid JSON in {path}: {exc}")
        return 2

    checks = data.get("checks")
    if not isinstance(checks, list):
        print("[FAIL] matrix must contain a list field 'checks'")
        return 2

    names = set()
    for idx, row in enumerate(checks):
        if not isinstance(row, dict):
            print(f"[FAIL] check[{idx}] must be an object")
            return 2
        name = row.get("name")
        required = row.get("required")
        if not isinstance(name, str) or not name:
            print(f"[FAIL] check[{idx}] missing non-empty 'name'")
            return 2
        if not isinstance(required, bool):
            print(f"[FAIL] check[{idx}] '{name}' missing boolean 'required'")
            return 2
        names.add(name)

    missing = sorted(REQUIRED_CHECKS - names)
    if missing:
        print(f"[FAIL] missing required check definitions: {', '.join(missing)}")
        return 2

    print("[OK] gate matrix valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
