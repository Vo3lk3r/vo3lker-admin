#!/usr/bin/env python3
"""Select impacted test paths from changed files."""

from __future__ import annotations

import argparse
import subprocess
import sys


RULES = [
    ("eval/", ["tests/test_evaluators_smoke.py", "tests/test_evaluator_runner.py", "tests/test_determinism.py"]),
    ("tools/security/", ["tests/tools/test_gitguardian_autopilot_smoke.py"]),
    ("src/tracing.py", ["tests/test_tracing.py"]),
    ("vo3lkr.ps1", ["tests/test_parallel_dryrun.ps1"]),
    (".github/workflows/", ["tests/test_deterministic_parallel.py"]),
    ("src/compliance_snapshot.py", ["tests/test_phase14_compliance_evidence_pack.py"]),
    ("tools/gitguardian_autopilot/", ["tests/tools/test_gitguardian_autopilot_smoke.py"]),
]


def changed(base: str, head: str) -> list[str]:
    proc = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...{head}"],
        check=True,
        capture_output=True,
        text=True,
    )
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--output", default="reports/impacted_tests.txt")
    args = parser.parse_args()

    files = changed(args.base, args.head)
    selected: list[str] = []
    for path in files:
        for prefix, tests in RULES:
            if path.startswith(prefix) or path == prefix:
                selected.extend(tests)

    # Deduplicate while preserving order.
    seen: set[str] = set()
    unique = [t for t in selected if not (t in seen or seen.add(t))]

    if not unique:
        unique = ["tests"]

    with open(args.output, "w", encoding="utf-8") as handle:
        for test in unique:
            handle.write(f"{test}\n")

    print(f"Wrote {args.output} ({len(unique)} entries)")
    for test in unique:
        print(test)
    return 0


if __name__ == "__main__":
    sys.exit(main())
