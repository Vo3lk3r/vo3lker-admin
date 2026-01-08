# 📋 Phase 3.2 Execution Checklist

## PRE-LAUNCH (Right Now)

- [ ] Read PHASE_3_2_README.md (5 min)
- [ ] Read PHASE_3_2_QUICKSTART.md (2 min)
- [ ] Skim PHASE_3_2_PRO_EXECUTION.md (understand Day 1 + Day 2)
- [ ] Verify branch `feat/phase3-1-baseline` exists locally
- [ ] Verify git status is clean (`git status`)
- [ ] Verify venv activated (check PowerShell prompt: `.venv`)

## DAY 1: TRIAGE (3-4 Hours)

### Phase 1A: Setup (10 min)

- [ ] Create branch: `git switch -c feat/phase3-2-batch1`
- [ ] Verify branch created: `git branch -vv`
- [ ] Run baseline (optional, if needed): `python -m eval.run_baseline --out eval_out_check`
- [ ] Run analyzer: `python tools/analyze_failures.py`
- [ ] Review output (shows top-10 IDs)

### Phase 1B: Manual Testing (3 hours)

For **each of 10 scenarios**:

#### Scenario 1: [ID]

- [ ] Load scenario from JSON: `$scenarios | Where { $_.id -eq '[ID]' }`
- [ ] Extract command: `$scenario.input.command`
- [ ] Run command manually (use `-Smoke` if possible)
- [ ] Capture exit code: `$LASTEXITCODE`
- [ ] Capture output: copy relevant lines
- [ ] Compare with expected: `$scenario.expected`
- [ ] Check pattern match: does output contain expected patterns?
- [ ] Classify (pick exactly ONE):
  - [ ] **SUCCESS** (exit 0 + pattern matches)
  - [ ] **EXPECTED_FAIL** (exit 2 + error is intentional)
  - [ ] **REAL_BUG** (code needs fixing, NOT expectation change)
- [ ] Document in PHASE_3_2_TRIAGE_RESULTS.md
- [ ] Confidence: HIGH / MEDIUM / LOW (circle one)

#### Scenario 2-10: [Repeat above for each]

### Phase 1C: Triage Document (30 min)

- [ ] TRIAGE_RESULTS.md: Summary table filled (all 10 rows)
- [ ] TRIAGE_RESULTS.md: Detailed sections filled (all 10 scenarios)
- [ ] Count classifications:
  - [ ] SUCCESS: ___
  - [ ] EXPECTED_FAIL: ___
  - [ ] REAL_BUG: ___
- [ ] No "fake green" classifications (verify each real)
- [ ] Confidence >= MEDIUM for all (no "GUESSES")

### Phase 1D: Quality Gate

- [ ] All 10 scenarios tested manually ✓
- [ ] All 10 scenarios documented in TRIAGE_RESULTS.md ✓
- [ ] No "fake green" fixes (classification enforced) ✓
- [ ] Ready to proceed to Day 2 ✓

## DAY 2: FIX & VALIDATE (1-2 Hours)

### Phase 2A: Update Scenarios (30 min)

```powershell
$scenarios = @(Get-Content eval/baseline/scenarios_merged.jsonl | ConvertFrom-Json)
```

For **each of 10 scenarios** (from TRIAGE_RESULTS.md):

#### For SUCCESS-class scenario:

- [ ] `$scenario.expected.exit_code = 0`
- [ ] `$scenario.meta.classification = "SUCCESS"`
- [ ] `$scenario.meta.success_marker = "[keyword]"`

#### For EXPECTED_FAIL-class scenario:

- [ ] `$scenario.expected.exit_code = 2`
- [ ] Add error pattern: `$scenario.expected.contains = @("[error_pattern]")`
- [ ] `$scenario.meta.classification = "EXPECTED_FAIL"`
- [ ] `$scenario.meta.error_reason = "[reason]"`

#### For REAL_BUG-class scenario:

- [ ] Apply code fix first (in source file)
- [ ] `$scenario.meta.classification = "REAL_BUG"`
- [ ] `$scenario.meta.code_fix_required = "true"`
- [ ] `$scenario.meta.note = "[description of fix]"`

#### After All Updates:

- [ ] Save scenarios:
  ```powershell
  $scenarios | ForEach-Object { ConvertTo-Json -InputObject $_ -Depth 10 } `
    | Out-File eval/baseline/scenarios_merged.jsonl -Encoding utf8
  ```

### Phase 2B: Guardrail Validation (5 min)

**Guardrail #1: Classification**

- [ ] Run: `python tools/scenario_validator.py eval/baseline/scenarios_merged.jsonl`
- [ ] Result: Exit code 0 (all scenarios valid)
- [ ] If failed: Fix scenario JSON syntax

**Guardrail #2: Command Safety**

- [ ] Run: `python tools/command_safety_validator.py eval/baseline/scenarios_merged.jsonl`
- [ ] Result: Exit code 0 (all commands CI-safe)
- [ ] If exit code 10: Remove dangerous commands

### Phase 2C: Test Suite (5 min)

- [ ] Run: `pytest -q --tb=short`
- [ ] Result: All pass (137/137 expected)
- [ ] If any fail: Debug before continuing

### Phase 2D: Baseline Run (2 min)

- [ ] Run: `python -m eval.run_baseline --scenarios eval/baseline/scenarios_merged.jsonl --out eval_out_check --threshold 0.70`
- [ ] Capture: `pass_rate` value from output
- [ ] Expected: >= 0.75 (improvement from 0.736)
- [ ] If not: Check scenario updates were saved

### Phase 2E: Commit (5 min)

**Before committing**, verify:

- [ ] All guardrails PASS (exit 0)
- [ ] All tests PASS
- [ ] Baseline shows improvement
- [ ] Git status shows only eval/baseline/scenarios_merged.jsonl changed (or code fixes)

**Commit message (MUST INCLUDE classification summary)**:

```
git commit -m @"
feat(p3-2): batch1 triage + classification alignment

CLASSIFICATION SUMMARY:
- SUCCESS: [N] scenarios (exit_code=0)
  - [ID1], [ID2], ...
- EXPECTED_FAIL: [N] scenarios (exit_code=2)
  - [ID1], [ID2], ...
- REAL_BUG: [N] scenarios (code fix applied)
  - [ID1]: [brief description]
  ...

RESULTS:
- Baseline before: 73.6% (78/106)
- Baseline after: XX% (NN/106)
- Delta: +NN scenarios (+X%)
- Failures remaining: XX

VALIDATION:
- scenario_validator.py: PASS ✓
- command_safety_validator.py: PASS ✓
- pytest: 137/137 PASS ✓
- Manual testing: 10/10 scenarios verified ✓

EVIDENCE:
- PHASE_3_2_TRIAGE_RESULTS.md (manual test notes)
- eval_out_check/baseline_results.json (before/after)
- eval_out_check/baseline_summary.md (pass-rate comparison)
"@
```

- [ ] Git commit succeeded

### Phase 2F: Push (2 min)

- [ ] Run: `git push -u origin feat/phase3-2-batch1`
- [ ] Verify: Push succeeded (no rejections)

## POST-EXECUTION

### Create PR (5 min)

On GitHub:

- [ ] Create PR: feat/phase3-2-batch1 → feat/phase3-1-baseline
- [ ] Title: `feat(p3-2): batch1 triage + classification framework`
- [ ] Description (template):

```
## Summary
Fixed top 10 failing scenarios (NON_ZERO_EXIT) through classification-based approach.

## Classification Results
- SUCCESS: [N] scenarios
- EXPECTED_FAIL: [N] scenarios
- REAL_BUG: [N] scenarios

## Baseline Impact
- Before: 73.6% (78/106)
- After: XX% (NN/106)
- Delta: +NN (+X%)

## Evidence
- PHASE_3_2_TRIAGE_RESULTS.md (manual testing documentation)
- Guardrail validations: PASS ✓
- pytest: PASS ✓
- Local baseline: PASS ✓

## Risk Assessment
RISK LEVEL: LOW
- Scenario changes only (no code changes except compliance_snapshot.py fuzz guard)
- All changes tested locally
- Easy to revert if needed
```

- [ ] Add labels: `phase-3`, `enhancement`, `testing`
- [ ] Request review

### Monitor (After Merge)

- [ ] Merge to feat/phase3-1-baseline
- [ ] Run CI 3-5 times (observe stability)
- [ ] If stable → Plan Batch 2
- [ ] If plateau → Reassess and defer to Phase 3.3

## QUALITY GATES (All Must Pass Before Commit)

| Gate | Command | Expected | Status |
|------|---------|----------|--------|
| Classification Validator | `python tools/scenario_validator.py ...` | Exit 0 | ☐ |
| Command Safety Validator | `python tools/command_safety_validator.py ...` | Exit 0 | ☐ |
| Pytest | `pytest -q` | 137/137 pass | ☐ |
| Baseline | `python -m eval.run_baseline ...` | >= 75% | ☐ |
| Commit Message | Manual check | Includes classification | ☐ |

---

## REALISTIC OUTCOMES

### Best Case (All exit code fixes)
```
Before: 73.6%
After Batch 1: 78% (+4.4%)
Timeline: Immediate
```

### Realistic Case (Mixed issues)
```
Before: 73.6%
After Batch 1: 76.4% (+2.8%)
After Batch 2: 80% (+3.6%)
Timeline: 2 weeks
```

### Conservative Case (More complex fixes needed)
```
Before: 73.6%
After Batch 1: 75.5% (+1.9%)
After Batch 2: 77.6% (+2.1%)
Need Batch 3 for 85%
Timeline: 3-4 weeks
```

**If plateau at Batch 2**: Mark remaining as P2 for Phase 3.3

---

## ANTI-PATTERNS (NEVER DO THESE)

- [ ] ❌ Change exit code without testing
- [ ] ❌ Copy classification from similar scenario without verification
- [ ] ❌ Skip guardrail validators
- [ ] ❌ Add destructive commands to scenario
- [ ] ❌ Commit without TRIAGE_RESULTS.md evidence
- [ ] ❌ Claim 85% after 1 batch (unrealistic)

---

## KEY REMINDERS

✅ **DO**: Classify each fix as SUCCESS/EXPECTED_FAIL/REAL_BUG
✅ **DO**: Run both guardrails before committing
✅ **DO**: Document evidence in TRIAGE_RESULTS.md
✅ **DO**: Expect 75-78% after Batch 1 (realistic)

❌ **DON'T**: Change expectations to match reality ("fake green")
❌ **DON'T**: Skip guardrails or tests
❌ **DON'T**: Promise 85% after 1 batch

---

## TIME TRACKING

| Phase | Estimated | Actual | Notes |
|-------|-----------|--------|-------|
| Pre-Launch (read docs) | 10 min | ___ | |
| Day 1: Manual Testing | 3-4 hrs | ___ | 10 scenarios |
| Day 1: Triage Document | 30 min | ___ | TRIAGE_RESULTS.md |
| Day 2: Update Scenarios | 30 min | ___ | 10 fixes |
| Day 2: Validate + Commit | 15 min | ___ | Guardrails + push |
| Post: PR + Monitor | 30 min | ___ | PR creation |
| **TOTAL** | **~5 hours** | ___ | |

---

**Checklist Version**: 1.0
**Status**: Ready to Use
**Last Updated**: January 2025

🟢 **YOU ARE READY TO START**

→ Proceed to PHASE_3_2_QUICKSTART.md
