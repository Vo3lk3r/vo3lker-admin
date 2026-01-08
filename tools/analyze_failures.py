#!/usr/bin/env python3
"""
Phase 3.2 Day 1 — Top-10 Failure Analyzer

Extracts top 10 failing scenarios from baseline and prepares triage template.
"""

import json
import sys
from pathlib import Path

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")


def extract_top_failures(baseline_results: Path, limit: int = 10) -> list[dict]:
    """Extract top N failing scenarios."""
    try:
        with baseline_results.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"❌ Failed to load baseline results: {e}")
        return []

    failures = [r for r in data.get("results", []) if not r.get("pass", False)]
    return failures[:limit]


def generate_triage_template(failures: list[dict]) -> str:
    """Generate TRIAGE_RESULTS.md template."""
    template = """# Phase 3.2 Triage Results — Batch 1

**Date**: [TODAY]
**Branch**: feat/phase3-2-batch1
**Baseline Before**: 73.6% (78/106)
**Baseline After**: [RUN AFTER FIXES]

---

## Triage Summary

| # | ID | Class | Command (Snippet) | Exit Code | Fix Plan |
|-|-|-|-|-|-|
"""

    for i, failure in enumerate(failures, 1):
        scenario_id = failure.get("id", "?")
        reason_codes = ", ".join(failure.get("reason_codes", []))
        template += f"| {i} | `{scenario_id}` | TBD | [TEST] | [ACTUAL] | [FIX] |\n"

    template += """
---

## Detailed Triage (Fill After Manual Testing)

"""

    for failure in failures:
        scenario_id = failure.get("id", "?")
        template += rf"""
### {scenario_id}

**Scenario Details**:
\`\`\`
(Paste scenario definition from eval/baseline/scenarios_merged.jsonl here)
\`\`\`

**Manual Test**:
\`\`\`powershell
# Run command below:
# (REPLACE THIS WITH ACTUAL COMMAND FROM SCENARIO)

# Capture:
# - Exit code: ?
# - Output (key lines):
# - Does it match expected pattern? YES / NO
\`\`\`

**Result**:
- Classification: [ ] SUCCESS / [ ] EXPECTED_FAIL / [ ] REAL_BUG
- Actual Exit Code: ?
- Expected Exit Code (from scenario): ?
- Pattern Match: YES / NO
- Confidence: HIGH / MEDIUM / LOW

**Fix Plan** (1 sentence):
[Describe what changes to make in scenario JSON or code]

**Notes**:
(any issues found during testing)

---
"""

    return template


def main():
    baseline_results = Path("eval_out_check/baseline_results.json")

    if not baseline_results.exists():
        print(f"❌ Baseline results not found: {baseline_results}")
        print("Run: python -m eval.run_baseline --out eval_out_check --threshold 0.70")
        return 1

    failures = extract_top_failures(baseline_results, limit=10)

    if not failures:
        print("✅ No failures found!")
        return 0

    print(f"📊 Top {len(failures)} failures:")
    print()
    for i, f in enumerate(failures, 1):
        print(
            f"{i}. {f.get('id'):30} | score={f.get('score', 0):.2f} | reasons={', '.join(f.get('reason_codes', [])[:2])}"
        )

    print()
    print("Generating TRIAGE_RESULTS.md template...")
    template = generate_triage_template(failures)

    triage_file = Path("PHASE_3_2_TRIAGE_RESULTS.md")
    triage_file.write_text(template, encoding="utf-8")

    print(f"✅ Template created: {triage_file}")
    print()
    print("📋 Next steps:")
    print("1. Open PHASE_3_2_TRIAGE_RESULTS.md")
    print("2. For each scenario:")
    print("   a. Copy scenario definition from eval/baseline/scenarios_merged.jsonl")
    print("   b. Test command manually in pwsh")
    print("   c. Fill in actual exit code, output, classification")
    print("3. Save file")
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
