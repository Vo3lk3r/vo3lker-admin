# Phase 3.2 Failure Triage — Top 10 Scenarios

**Generated**: January 8, 2026
**Baseline**: 73.6% pass-rate (78/106)
**Focus**: Exit code misclassification + contract fixes

---

## 🎯 Top 10 Failing Scenarios

| # | Scenario ID | Score | Reason Codes | Category |
|---|-------------|-------|------|----------|
| 1 | `blocklist_001` | 0.24 | NON_ZERO_EXIT, LOW_COMPLETENESS, LOW_CLARITY | blocklist |
| 2 | `bootstrap_002` | 0.24 | NON_ZERO_EXIT, LOW_COMPLETENESS, LOW_CLARITY | bootstrap |
| 3 | `cleanup_004` | 0.24 | NON_ZERO_EXIT, LOW_COMPLETENESS, LOW_CLARITY | cleanup |
| 4 | `csvregister_003` | 0.24 | NON_ZERO_EXIT, LOW_COMPLETENESS, LOW_CLARITY | csvregister |
| 5 | `edgecase_blocklist_nested_027` | 0.24 | NON_ZERO_EXIT, LOW_COMPLETENESS, LOW_CLARITY | edgecase |
| 6 | `edgecase_case_pack_missing_schema_020` | 0.24 | NON_ZERO_EXIT, LOW_COMPLETENESS, LOW_CLARITY | edgecase |
| 7 | `edgecase_connector_api_rate_limit_018` | 0.24 | NON_ZERO_EXIT, LOW_COMPLETENESS, LOW_CLARITY | edgecase |
| 8 | `edgecase_corrupted_csv_004` | 0.24 | NON_ZERO_EXIT, LOW_COMPLETENESS, LOW_CLARITY | edgecase |
| 9 | `edgecase_db_connection_002` | 0.24 | NON_ZERO_EXIT, LOW_COMPLETENESS, LOW_CLARITY | edgecase |
| 10 | `edgecase_disk_full_003` | 0.24 | NON_ZERO_EXIT, LOW_COMPLETENESS, LOW_CLARITY | edgecase |

**Pattern**: All 10 failures share identical reason codes (NON_ZERO_EXIT, LOW_COMPLETENESS, LOW_CLARITY, BELOW_QUALITY_THRESHOLD) with score 0.24 (minimum).

---

## 📋 Investigation Checklist

For each scenario, you'll need to:

1. **Look up scenario definition** in `eval/baseline/scenarios_merged.jsonl`
   ```powershell
   Select-String -Path eval/baseline/scenarios_merged.jsonl -Pattern 'blocklist_001' | ConvertFrom-Json
   ```

2. **Test command manually** in PowerShell
   ```powershell
   # Example for blocklist_001
   pwsh ./vo3lkr.ps1 paths
   $LASTEXITCODE
   ```

3. **Capture actual behavior**:
   - Actual exit code
   - Output snippet (first 200 chars)
   - Whether command works correctly (semantics pass but exit code wrong?)

4. **Determine root cause**:
   - Exit code 0 (success) but scenario expects 1? → Update scenario
   - Exit code 1 (failure) but expected 0? → Check command or mark as expected fail (exit 2)
   - Output matches but semantic quality low? → Check "contains" pattern
   - Dependency missing? → Document as P2 (skip for now)

5. **Update scenario** (if applicable):
   ```json
   {
     "id": "blocklist_001",
     "category": "blocklist",
     "input": {
       "command": "paths"
     },
     "expected": {
       "exit_code": 0,  // ← CHANGE THIS (was 1?)
       "contains": ["VO3LK3R_HOME"]  // ← VALIDATE PATTERN
     },
     "meta": {"source": "cli_paths", "note": "Fixed exit code classification"}
   }
   ```

---

## 🔍 Scenario-by-Scenario Template

Use this template for each of the 10 scenarios:

```markdown
### blocklist_001

**Current Definition**:
```json
{
  "id": "blocklist_001",
  "category": "blocklist",
  "input": { "command": "..." },
  "expected": { "exit_code": 1, "contains": [...] }
}
```

**Manual Test**:
```powershell
# Run the command
pwsh ./vo3lkr.ps1 [command] [args]

# Check exit code
$LASTEXITCODE

# Check output
# (copy relevant snippet)
```

**Result**:
- Actual exit code: `_____`
- Expected exit code (from scenario): `1`
- Output matches pattern: YES / NO

**Analysis**:
[ ] Command syntax is wrong → Fix command in scenario
[ ] Command is correct but exit code wrong → Update expected exit code
[ ] Command works but pattern mismatch → Check "contains" filter
[ ] Missing dependency → Mark P2, skip for now

**Action**:
- [ ] No change needed (already aligned)
- [ ] Update expected_exit_code to: `_____`
- [ ] Update contains pattern to: `_____`
- [ ] Mark as P2 backlog (dependency issue)

**Confidence**: HIGH / MEDIUM / LOW
```

---

## 🚀 Quick Start

### Step 1: View Scenario Definition (blocklist_001)

```powershell
cd C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check
$scenarios = Get-Content eval/baseline/scenarios_merged.jsonl -Raw | ConvertFrom-Json
$blocklist_001 = $scenarios | Where-Object { $_.id -eq 'blocklist_001' }
$blocklist_001 | ConvertTo-Json -Depth 5
```

### Step 2: Test Command Manually

```powershell
# Example: assuming blocklist_001 uses "paths" command
pwsh ./vo3lkr.ps1 paths
$LASTEXITCODE
```

### Step 3: Classify & Document

Fill in the template above, repeat for scenarios 2-10.

---

## 📊 Triage Status Tracker

Create a spreadsheet or use this table to track progress:

| Scenario | Command | Actual Exit | Expected Exit | Action | Status |
|----------|---------|-------------|---------------|--------|--------|
| blocklist_001 | paths | ? | 1 | TBD | ⏳ |
| bootstrap_002 | bootstrap -Overwrite | ? | ? | TBD | ⏳ |
| cleanup_004 | cleanup | ? | ? | TBD | ⏳ |
| csvregister_003 | ? | ? | ? | TBD | ⏳ |
| edgecase_* | (various) | ? | ? | TBD | ⏳ |

---

## 💡 Common Patterns to Look For

1. **Command not found** (exit 1)
   → Fix command syntax in scenario, or mark as P2 if command doesn't exist

2. **Expected failure but exit code 1** (should be exit 2)
   → Update scenario: `"expected": {"exit_code": 2, ...}`

3. **Command syntax error in scenario**
   → Fix command flags/args, retest

4. **Output pattern mismatch**
   → Command succeeds (exit 0) but "contains" pattern wrong
   → Update scenario: `"expected": {"contains": ["correct_pattern"]}`

5. **Azure/External dependency missing**
   → Mark as P2 (skip until dependency available)
   → Document in "meta": `{"skip_reason": "azure_openai_not_configured"}`

---

## 🔗 Related Scenarios

**Note**: Scenarios may cluster by category. Example:
- `blocklist_001`, `edgecase_blocklist_nested_027` → both test blocklist functionality
- `bootstrap_002`, `edgecase_case_pack_missing_schema_020` → both test bootstrap

Consider fixing category-level issues together to maximize impact.

---

## 📝 Next Steps After Triage

1. **Day 1 end**: Complete manual tests for all 10 scenarios
2. **Day 2 start**: Update scenarios_merged.jsonl with fixes
3. **Day 2 mid**: Run baseline again, measure pass-rate improvement
4. **Day 2 end**: Commit + PR with "feat(p3-2): classify exit codes batch 1"

---

## ❓ Questions?

- **Is scenario lock policy enforced?** YES. Any changes to `scenarios_merged.jsonl` must be version-controlled + peer-reviewed.
- **Can we delete failing scenarios?** NO. Skip P2 scenarios but don't delete; document reason.
- **How long should triage take?** ~1 hour per scenario (including manual testing).

---

**Owner**: Phase 3.2 Sprint
**Created**: January 8, 2026
**Status**: Ready for investigation
