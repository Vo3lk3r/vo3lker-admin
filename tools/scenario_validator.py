#!/usr/bin/env python3
"""
Scenario Classification Validator — Phase 3.2 Guardrail #1

Ensures every scenario fix follows strict classification:
- SUCCESS (exit 0, clear success marker)
- EXPECTED_FAIL (exit 2, error pattern required)
- REAL BUG (code fix, not expectation bending)

Run as pre-commit hook or in CI to prevent "fake green" fixes.
"""

import json
import sys
from pathlib import Path
from typing import Literal

ClassType = Literal["SUCCESS", "EXPECTED_FAIL", "REAL_BUG"]


class ScenarioValidator:
    """Validate scenario against classification rules."""

    VALID_CLASSES = {"SUCCESS", "EXPECTED_FAIL", "REAL_BUG"}

    @staticmethod
    def validate_success(scenario: dict) -> tuple[bool, str]:
        """Validate SUCCESS classification (exit 0 required)."""
        expected = scenario.get("expected", {})
        exit_code = expected.get("exit_code")

        if exit_code != 0:
            return False, f"SUCCESS requires exit_code=0, got {exit_code}"

        contains = expected.get("contains", [])
        if not contains or len(contains) == 0:
            return False, "SUCCESS requires 'contains' pattern (success marker)"

        meta = scenario.get("meta", {})
        if "success_marker" not in meta or not meta.get("success_marker"):
            return False, "SUCCESS requires meta.success_marker documented"

        return True, "✓ SUCCESS valid"

    @staticmethod
    def validate_expected_fail(scenario: dict) -> tuple[bool, str]:
        """Validate EXPECTED_FAIL classification (exit 2 + error pattern required)."""
        expected = scenario.get("expected", {})
        exit_code = expected.get("exit_code")

        if exit_code != 2:
            return False, f"EXPECTED_FAIL requires exit_code=2, got {exit_code}"

        contains = expected.get("contains", [])
        if not contains or len(contains) == 0:
            return False, "EXPECTED_FAIL requires 'contains' pattern (error marker)"

        # At least one pattern must indicate an error
        error_patterns = [
            c
            for c in contains
            if any(err in c.lower() for err in ["error", "fail", "missing", "not found", "denied", "invalid"])
        ]
        if not error_patterns:
            return False, f"EXPECTED_FAIL requires error pattern in 'contains', got {contains}"

        meta = scenario.get("meta", {})
        if "error_reason" not in meta or not meta.get("error_reason"):
            return False, "EXPECTED_FAIL requires meta.error_reason (why it fails)"

        return True, "✓ EXPECTED_FAIL valid"

    @staticmethod
    def validate_real_bug(scenario: dict, requires_code_fix: bool = True) -> tuple[bool, str]:
        """Validate REAL_BUG classification (requires code fix note)."""
        meta = scenario.get("meta", {})

        if "classification" not in meta or meta.get("classification") != "REAL_BUG":
            return False, "REAL_BUG requires meta.classification='REAL_BUG'"

        if "code_fix_required" not in meta:
            return False, "REAL_BUG requires meta.code_fix_required='true' + description"

        if requires_code_fix and not meta.get("code_fix_required"):
            return False, f"REAL_BUG marked but no code fix prepared. Got: {meta.get('code_fix_required')}"

        if "note" not in meta or not meta.get("note"):
            return False, "REAL_BUG requires meta.note explaining the bug"

        return True, "✓ REAL_BUG valid (code fix required)"

    def validate_scenario(self, scenario: dict) -> tuple[bool, ClassType | None, str]:
        """
        Validate scenario and return classification.

        Returns: (is_valid, classification, message)
        """
        meta = scenario.get("meta", {})
        classification = meta.get("classification", "UNKNOWN")

        if classification not in self.VALID_CLASSES:
            return False, None, f"Unknown classification: {classification}. Valid: {self.VALID_CLASSES}"

        if classification == "SUCCESS":
            valid, msg = self.validate_success(scenario)
            return valid, "SUCCESS" if valid else None, msg

        elif classification == "EXPECTED_FAIL":
            valid, msg = self.validate_expected_fail(scenario)
            return valid, "EXPECTED_FAIL" if valid else None, msg

        elif classification == "REAL_BUG":
            valid, msg = self.validate_real_bug(scenario)
            return valid, "REAL_BUG" if valid else None, msg

        return False, None, f"Validation failed for {classification}"


def validate_scenarios_file(scenarios_path: Path) -> int:
    """
    Validate all scenarios in JSONL file.

    Returns: exit code (0=all pass, 1=any fail)
    """
    if not scenarios_path.exists():
        print(f"❌ File not found: {scenarios_path}")
        return 1

    validator = ScenarioValidator()
    lines = scenarios_path.read_text(encoding="utf-8").strip().split("\n")
    failures = []
    by_class = {"SUCCESS": 0, "EXPECTED_FAIL": 0, "REAL_BUG": 0, "UNKNOWN": 0}

    print(f"Validating {len(lines)} scenarios...")

    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue

        try:
            scenario = json.loads(line)
        except json.JSONDecodeError as e:
            print(f"❌ Line {i}: JSON parse error: {e}")
            failures.append((i, "JSON_ERROR", str(e)))
            continue

        scenario_id = scenario.get("id", f"?{i}")
        is_valid, classification, msg = validator.validate_scenario(scenario)

        if not is_valid:
            print(f"❌ {scenario_id}: {msg}")
            failures.append((i, scenario_id, msg))
        else:
            by_class[classification] += 1
            print(f"✓ {scenario_id}: {classification}")

    print("\n" + "=" * 70)
    print("Summary:")
    print(f"  SUCCESS:       {by_class['SUCCESS']}")
    print(f"  EXPECTED_FAIL: {by_class['EXPECTED_FAIL']}")
    print(f"  REAL_BUG:      {by_class['REAL_BUG']}")
    print(f"  UNKNOWN:       {by_class['UNKNOWN']}")

    if failures:
        print(f"\n❌ {len(failures)} validation failures:")
        for line_num, scenario_id, msg in failures[:5]:  # Show first 5
            print(f"  Line {line_num} ({scenario_id}): {msg}")
        if len(failures) > 5:
            print(f"  ... and {len(failures) - 5} more")
        return 1

    print(f"\n✅ All {len(lines)} scenarios valid!")
    return 0


if __name__ == "__main__":
    scenarios_file = Path("eval/baseline/scenarios_merged.jsonl")
    if len(sys.argv) > 1:
        scenarios_file = Path(sys.argv[1])

    exit_code = validate_scenarios_file(scenarios_file)
    sys.exit(exit_code)
