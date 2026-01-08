#!/usr/bin/env python3
"""
Command Safety Validator — Phase 3.2 Guardrail #2

Prevents destructive/unsafe commands in CI-baseline scenarios.

Forbidden in CI:
- rm/del/Remove-Item (file deletion)
- Set-ItemProperty (registry/system changes)
- Move/Rename without sandbox
- Network/credential operations

Allowed only:
- Smoke/Plan/DryRun modes
- Read-only checks
- Writes to eval_out, .pytest_tmp (temp directories)
"""

import json
import re
import sys
from pathlib import Path
from typing import Literal

CommandRisk = Literal["SAFE", "UNSAFE", "WARN"]


class CommandSafetyValidator:
    """Validate commands for CI safety."""

    # Commands that are destructive (forbidden in CI)
    FORBIDDEN_PATTERNS = [
        r"Remove-Item",
        r"del\s+",
        r"rm\s+",
        r"rmdir",
        r"Remove-ItemProperty",
        r"Set-ItemProperty",
        r"Move-Item\s+(?!.*-Confirm:\$false)",  # Move without confirm
        r"Rename-Item",
        r"Clear-Item",
        r"Invoke-WebRequest.*-OutFile",
        r"wget\s+",
        r"curl\s+(?!.*-o\s*/dev/null)",
        r"git\s+rm\s+",
        r"git\s+push\s+(?!.*--dry-run)",
    ]

    # Safe operation flags (make command safer)
    SAFE_FLAGS = [
        "-WhatIf",
        "-Confirm:$false",
        "-Smoke",
        "-DryRun",
        "-Plan",
        "--dry-run",
        "--no-commit",
    ]

    # Safe output directories (OK to write to)
    SAFE_OUTPUT_DIRS = [
        "eval_out",
        ".pytest_tmp",
        "output/temp",
        "/tmp/",
        "C:\\Temp\\",
    ]

    @classmethod
    def assess_risk(cls, command: str) -> tuple[CommandRisk, str]:
        """
        Assess command safety.

        Returns: (SAFE|UNSAFE|WARN, reason)
        """
        if not command or not isinstance(command, str):
            return "SAFE", "Empty command"

        # Check for forbidden patterns
        for pattern in cls.FORBIDDEN_PATTERNS:
            if re.search(pattern, command, re.IGNORECASE):
                # Check if it has safe flags
                has_safe_flag = any(flag in command for flag in cls.SAFE_FLAGS)
                if not has_safe_flag:
                    return "UNSAFE", f"Matches forbidden pattern: {pattern}"

        # Check for safe output
        has_safe_output = any(dir_name in command for dir_name in cls.SAFE_OUTPUT_DIRS)

        # Check for credential/auth operations
        if any(auth_word in command.lower() for auth_word in ["credential", "password", "apikey", "token", "secret"]):
            if "AZURE_OPENAI" not in command:  # AZURE_OPENAI is OK (fallback mode)
                return "WARN", "Contains credential reference"

        # Check for network operations
        if re.search(r"http[s]?://|ftp://", command, re.IGNORECASE):
            if "-WhatIf" not in command:
                return "WARN", "Contains network operation (URL)"

        return "SAFE", "No forbidden patterns detected"

    @classmethod
    def validate_scenarios(cls, scenarios_path: Path) -> int:
        """
        Validate all scenario commands.

        Returns: exit code (0=all safe, 10=unsafe found, 1=error)
        """
        if not scenarios_path.exists():
            print(f"❌ File not found: {scenarios_path}")
            return 1

        lines = scenarios_path.read_text(encoding="utf-8").strip().split("\n")
        unsafe_count = 0
        warn_count = 0
        safe_count = 0

        print(f"Scanning {len(lines)} scenarios for unsafe commands...")

        for i, line in enumerate(lines, 1):
            if not line.strip():
                continue

            try:
                scenario = json.loads(line)
            except json.JSONDecodeError:
                continue

            scenario_id = scenario.get("id", f"?{i}")
            command = scenario.get("input", {}).get("command", "")

            risk, reason = cls.assess_risk(command)

            if risk == "UNSAFE":
                print(f"🔴 UNSAFE {scenario_id}: {command[:60]}..." f"\n      Reason: {reason}")
                unsafe_count += 1
            elif risk == "WARN":
                print(f"🟡 WARN   {scenario_id}: {reason}")
                warn_count += 1
            else:
                safe_count += 1

        print("\n" + "=" * 70)
        print(f"Summary: {safe_count} safe, {warn_count} warn, {unsafe_count} UNSAFE")

        if unsafe_count > 0:
            print(f"\n❌ Found {unsafe_count} unsafe commands (exit=10)")
            return 10  # Governance gate fail

        if warn_count > 0:
            print(f"\n⚠️  Found {warn_count} warnings (review before merge)")

        print("\n✅ All commands CI-safe (exit=0)")
        return 0


if __name__ == "__main__":
    scenarios_file = Path("eval/baseline/scenarios_merged.jsonl")
    if len(sys.argv) > 1:
        scenarios_file = Path(sys.argv[1])

    exit_code = CommandSafetyValidator.validate_scenarios(scenarios_file)
    sys.exit(exit_code)
