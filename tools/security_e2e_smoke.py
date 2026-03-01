#!/usr/bin/env python3
"""Run lightweight security automation smoke checks."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def run(cmd: list[str]) -> int:
    print(f"$ {' '.join(cmd)}")
    proc = subprocess.run(cmd, text=True)
    return proc.returncode


def main() -> int:
    failures = 0
    if Path("tools/security/secrets_audit/precommit_staged_scan.ps1").exists():
        failures += run(
            [
                "pwsh",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                "tools/security/secrets_audit/precommit_staged_scan.ps1",
            ]
        )
    else:
        print("[WARN] secrets audit script not found")

    if Path("tools/gitguardian_autopilot/guardian.py").exists():
        failures += run(["python", "tools/gitguardian_autopilot/guardian.py", "--help"])
    else:
        print("[WARN] gitguardian guardian script not found")

    if failures != 0:
        print("[FAIL] security smoke failed")
        return 2
    print("[OK] security smoke passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
