"""
P3-07 Scenario Expansion Plan

Current State:
- Total: 80 scenarios
- Pass rate: 50% (40 pass, 40 fail)
- Problem: Many categories have 100% failure rate (no passing baselines)

Expansion Goals:
- Target: 120-150 scenarios (50% increase)
- Improve category coverage with passing scenarios
- Add error path validation
- Multi-command workflow scenarios
- Edge case validation

Priority 1: Fix 100% Failure Categories (add passing baselines)
-------------------------------------------------------------
Categories with 0% pass rate (need positive baselines):
- blocklist (2 scenarios → add 2-3 passing)
- compatibility (2 → add 2-3 passing)
- csvregister (3 → add 3-4 passing)
- manifest (2 → add 2-3 passing)
- permissions (2 → add 2-3 passing)
- ssot (3 → add 3-4 passing)
- concurrency (1 → add 2-3 passing)
- recovery (1 → add 2-3 passing)

Target: +20-25 passing scenarios for these categories

Priority 2: Expand Core Workflows
----------------------------------
verify (10 scenarios, 90% pass):
- Add invalid flag combinations (error paths)
- Add missing dependency scenarios
- Add patch size validation (VO3LK3R_PATCH_MAX_MB)
Target: +5 scenarios

autopilot (8 scenarios, 87.5% pass):
- Add multi-stage workflow success cases
- Add partial failure + recovery scenarios
- Add content queue empty/invalid cases
Target: +5 scenarios

audit (2 scenarios, 50% pass):
- Add register validation scenarios
- Add schema mismatch scenarios
- Add missing SSOT folder scenarios
Target: +3 scenarios

Priority 3: Edge Cases & Error Paths
-------------------------------------
- Large input files (>1MB, >10MB, >100MB)
- Invalid JSON/CSV formats
- Unicode/encoding edge cases
- Circular dependencies
- Race conditions
- Timeout scenarios
- Disk full scenarios (if testable)
Target: +10-15 scenarios

Priority 4: Integration Scenarios
----------------------------------
- verify → autopilot → audit (full pipeline)
- case_pack with various evidence types
- compliance_snapshot date ranges
- statepack generation + validation
Target: +5-10 scenarios

Total Target: 80 + 45 = 125 scenarios
"""

# Scenario template structure:
SCENARIO_TEMPLATE = {
    "id": "category_nnn",
    "category": "category_name",
    "input": {"command": "pwsh ./vo3lkr.ps1 command", "prompt": "pwsh ./vo3lkr.ps1 command"},
    "expect": {"exit_code": 0, "contains": ["keyword1", "keyword2"]},
    "meta": {"source": "p3-07-expansion", "tags": ["cli", "expansion"]},
}

print(__doc__)
