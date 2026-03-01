#!/usr/bin/env python3
"""Validate branch protection policy against existing workflow names."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


NAME_RE = re.compile(r"^name:\s*(.+?)\s*$")


def parse_workflow_name(path: Path) -> str | None:
    for line in path.read_text(encoding="utf-8").splitlines():
        m = NAME_RE.match(line.strip())
        if m:
            return m.group(1).strip().strip('"').strip("'")
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy", default="config/branch_protection_policy.json")
    parser.add_argument("--profile", default="hardened")
    parser.add_argument("--workflows", default=".github/workflows")
    parser.add_argument("--out", default="reports/branch_protection_report.json")
    args = parser.parse_args()

    policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
    profiles = policy.get("profiles", {})
    profile = profiles.get(args.profile)
    if profile is None:
        print(f"[FAIL] unknown profile: {args.profile}")
        return 2

    required = set(profile.get("required_checks", []))
    workflow_dir = Path(args.workflows)
    existing: set[str] = set()
    for path in sorted(workflow_dir.glob("*.yml")):
        name = parse_workflow_name(path)
        if name:
            existing.add(name)

    missing = sorted(required - existing)
    report = {
        "profile": args.profile,
        "required_count": len(required),
        "existing_workflow_count": len(existing),
        "missing_required_checks": missing,
        "status": "pass" if not missing else "fail"
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if not missing else 2


if __name__ == "__main__":
    sys.exit(main())
