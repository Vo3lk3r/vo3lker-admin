#!/usr/bin/env python3
"""Check documentation drift based on path mapping rules."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def git_changed_files(base: str, head: str) -> list[str]:
    result = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...{head}"],
        check=True,
        capture_output=True,
        text=True,
    )
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def match_any(path: str, patterns: list[str]) -> bool:
    return any(path.startswith(pat) or path == pat for pat in patterns)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--map", default="config/docs_drift_map.json")
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--head", default="HEAD")
    args = parser.parse_args()

    rules = json.loads(Path(args.map).read_text(encoding="utf-8")).get("rules", [])
    changed = git_changed_files(args.base, args.head)
    changed_set = set(changed)

    failures: list[str] = []
    for rule in rules:
        match = rule.get("match_any", [])
        require = rule.get("require_any", [])
        if not match or not require:
            continue
        triggered = any(match_any(path, match) for path in changed)
        if not triggered:
            continue
        satisfied = any(req in changed_set for req in require)
        if not satisfied:
            failures.append(
                f"rule match={match} requires one of {require}"
            )

    if failures:
        print("[FAIL] docs drift detected")
        for item in failures:
            print(f" - {item}")
        return 2

    print("[OK] docs drift check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
