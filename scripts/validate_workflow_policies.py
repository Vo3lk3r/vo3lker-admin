#!/usr/bin/env python3
"""Validate GitHub workflows with actionlint and conftest."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def run(cmd: list[str]) -> int:
    proc = subprocess.run(cmd, check=False)
    return proc.returncode


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    workflows = root / ".github/workflows"
    policy = root / "policies/ci/workflow.rego"

    actionlint = shutil.which("actionlint")
    conftest = shutil.which("conftest")

    if not actionlint:
        print("ERROR: actionlint not found in PATH")
        return 1
    if not conftest:
        print("ERROR: conftest not found in PATH")
        return 1

    rc1 = run([actionlint, "-color"])
    rc2 = run([conftest, "test", str(workflows), "-p", str(policy)])

    if rc1 != 0 or rc2 != 0:
        return 1
    print("OK: workflow lint and policy checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
