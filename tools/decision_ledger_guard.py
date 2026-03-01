#!/usr/bin/env python3
"""Enforce ledger linkage for high-risk pull request changes."""

from __future__ import annotations

import argparse
import subprocess
import sys

RISKY_PREFIXES = (
    "governance/",
    "policies/",
    "tools/security/",
    "security_reports/",
)
RISKY_FILES = {
    "vo3lkr.ps1",
    "SECURITY.md",
    "SECRETS_POLICY.md",
}
LEDGER_FILE = "governance/decisions.jsonl"


def changed_files(base: str, head: str) -> list[str]:
    proc = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...{head}"],
        capture_output=True,
        text=True,
        check=True,
    )
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def is_risky(path: str) -> bool:
    if path in RISKY_FILES:
        return True
    if path.startswith(".env") or path.startswith("secrets/"):
        return True
    return any(path.startswith(prefix) for prefix in RISKY_PREFIXES)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--head", default="HEAD")
    args = parser.parse_args()

    files = changed_files(args.base, args.head)
    risky = [path for path in files if is_risky(path)]
    if not risky:
        print("[OK] no risky changes detected")
        return 0

    if LEDGER_FILE in files:
        print("[OK] risky changes detected and ledger updated")
        for path in risky:
            print(f" - {path}")
        return 0

    print("[FAIL] risky changes require ledger update")
    for path in risky:
        print(f" - {path}")
    print(f"Expected change in: {LEDGER_FILE}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
