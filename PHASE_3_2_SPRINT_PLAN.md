# Phase 3.2 Sprint Plan — Baseline Stabilization & Failure Triage

**Status**: Ready for execution (Phase 3.1 complete, baseline = 73.6%)
**Date**: January 8, 2026
**Target**: 85%+ pass-rate by end of sprint
**Branch**: `feat/phase3-2-baseline-sprint`

---

## 📊 Current State (Phase 3.1 Recap)

```
Baseline Pass-Rate: 73.6% (78/106 passing)
├── PASS: 78 scenarios
├── FAIL: 28 scenarios
│   ├── VALIDATION: 28
│   │   ├── NON_ZERO_EXIT: 28 (exit code != 0)
│   │   └── LOW_COMPLETENESS: 28
│   │   └── LOW_CLARITY: 28
│   └── LOW_CLARITY: 28
├── EXPECTED_FAIL_MATCH: 0 (exit 2 handling working)
└── THRESHOLD: 0.70 (Green: pass-rate >= 70%)
```

**Git Status**:
- Current: `feat/phase3-1-baseline` (SHA 11d2fe9)
- Baseline locked: `eval/baseline/scenarios_merged.jsonl` (frozen for determinism)
- CI Status: warn-only mode (`|| true` in baseline step)

---

## 🎯 Phase 3.2 Objectives

| Objective | Target | Current | Δ |
|-----------|--------|---------|---|
| Pass-rate | 85%+ | 73.6% | +11.4% |
| VALIDATION failures | <10 | 28 | -18 |
| Exit 1 count | 0 | 28 | -28 |
| EXPECTED_FAIL_MATCH | >2 | 0 | +2+ |
| CI stability | 3 green | Warn-only | Active |

---

## 📋 Failure Breakdown & Triage Plan

### Category 1: Exit Code Misclassification (28 failures)

**Root Cause**: Commands returning exit code 1 (unexpected/unclassified error) instead of:
- `0` → success (command worked)
- `2` → expected operational failure (legitimate error)
- `10` → governance gate failure (policy violation)

**Action Plan**:
1. **Extract Top-10 Failures** (Day 1 AM):
   ```powershell
   # Run baseline and extract bottom 10 failures (sort by reason code)
   python -m eval.run_baseline --scenarios eval/baseline/scenarios_merged.jsonl \
     --out eval_out_sprint3_2 --threshold 0.70 --json

   # Parse eval_out_sprint3_2/baseline_results.json for first 10 with NON_ZERO_EXIT
   ```

2. **Classify Each Scenario** (Day 1 PM):
   - Manual test each command in `pwsh`
   - Determine actual exit code (0, 1, 2, 10)
   - Document reason for exit code
   - Create 1 GitHub issue per scenario (template below)

3. **Batch Update Scenarios** (Day 2):
   - Update expected_exit_code in scenarios_merged.jsonl
   - Test each locally
   - Commit with "fix(p3-2): classify exit codes" message

**GitHub Issue Template**:
```markdown
### [SCENARIO] {scenario_id} — Exit Code Misclassification

**Category**: Exit Code Misclassification
**Priority**: P1
**Status**: Open

#### Problem
Scenario {scenario_id} expects exit code {expected} but actual is {actual}.

#### Command
\`\`\`powershell
{command}
\`\`\`

#### Expected Behavior
{brief description of expected behavior}

#### Actual Behavior
Exit code: {actual}
Output snippet: {output}

#### Root Cause
- [ ] Command syntax error (should be fixed)
- [ ] Expected operational failure (should be exit 2)
- [ ] Governance gate (should be exit 10)
- [ ] Other: _________

#### Fix
Update scenario `expected_exit_code` to `{new_code}` and retest.

**Assigned**: Sprint 3.2 Batch 1
```

---

## 🔧 Execution Plan (2-Day Sprint)

### Day 1: Triage & Classification

**AM (2 hours)**:
```
08:00 - Extract top-10 failures from baseline_results.json
08:15 - List scenario IDs + commands in spreadsheet
08:45 - Review failure patterns (group by exit code)
```

**PM (3 hours)**:
```
13:00 - Manual test scenario 1-3 (execute commands in pwsh, note exit codes)
14:00 - Create GitHub issues for scenarios 1-10 (copy template above)
15:30 - Document decision for each: exit 0, 2, or 10
16:00 - Prepare batch update list
```

**Deliverables**:
- [ ] GitHub issues for 10 scenarios (linked to Phase 3.2)
- [ ] Decision matrix (scenario → new exit code + reason)
- [ ] Prepared pull request (scenarios updated, ready to test)

### Day 2: Batch Fixes & Validation

**AM (2 hours)**:
```
08:00 - Create feat/phase3-2-batch1 branch
08:15 - Update scenarios_merged.jsonl with new exit codes
08:45 - Run pytest to validate JSON syntax
```

**PM (3 hours)**:
```
13:00 - Run baseline with updated scenarios
13:30 - Verify pass-rate improved (target: 75%+)
14:00 - If pass-rate still low, debug remaining failures
15:00 - Commit + push to feat/phase3-2-batch1
16:00 - Create PR with summary of fixes
```

**Deliverables**:
- [ ] Updated scenarios_merged.jsonl (10 fixes committed)
- [ ] Baseline run results (eval_out_sprint3_2/baseline_results.json)
- [ ] PR with pass-rate delta (73.6% → 75%+)

---

## 📈 Expected Outcomes

**After Batch 1 (Exit Code Classification)**:
- Pass-rate: 73.6% → 78%+ (remove 10 VALIDATION failures)
- VALIDATION failures: 28 → 18
- Exit 1 count: 28 → 18

**Batch 2 (Contract Mismatches)** — Parallel or Sequential:
- Fix remaining contract issues (expected vs actual contains)
- Expected outcome: 78% → 82%

**Batch 3 (Determinism Guards)** — Final polish:
- Add guards to prevent fuzz failures
- Expected outcome: 82% → 85%+

---

## 🚀 Quick-Start Command

```powershell
# Activate venv
& .\.venv\Scripts\Activate.ps1

# Run baseline (Day 1 start)
python -m eval.run_baseline --scenarios eval/baseline/scenarios_merged.jsonl `
  --out eval_out_sprint3_2 --threshold 0.70 --json

# Extract failures (top 10)
$results = Get-Content eval_out_sprint3_2/baseline_results.json | ConvertFrom-Json
$failures = $results.results | Where-Object { $_.status -ne "PASS" } | Select-Object -First 10
$failures | ForEach-Object { Write-Host "$($_.scenario_id): exit=$($_.exit_code) reason=$($_.reason)" }

# List for GitHub issues
$failures | ConvertTo-Json -Depth 2 | Out-File eval_failures_triage.json
```

---

## 🔄 Rollback Plan (if needed)

If new issues arise during Day 2:
```powershell
# Restore previous scenarios
git checkout HEAD~1 eval/baseline/scenarios_merged.jsonl

# Re-run baseline
python -m eval.run_baseline --scenarios eval/baseline/scenarios_merged.jsonl --out eval_out_rollback
```

---

## 📊 Monitoring & Success Criteria

### Metric Tracking

| Metric | Target | Checkpoint |
|--------|--------|-----------|
| Pass-rate | 85%+ | End of sprint |
| Batch 1 completion | Day 2 EOD | Commit pushed |
| GitHub issues closed | 10 | Day 2 PM |
| PR review time | <1hr | Day 2 evening |
| CI green | 3 runs | Day 3+ |

### Gate Transition (Stage B Activation)

After Phase 3.2 passes 3 consecutive CI runs at 75%+:
1. Remove `|| true` from `.github/workflows/ci-quality.yml` baseline step
2. Enforce threshold gate (PR fails if pass-rate < 0.70)
3. Update branch protection rules
4. Document in BASELINE_ROADMAP.md

---

## 📝 Related Documents

- **BASELINE_ROADMAP.md** — High-level phases 3.1–3.2 + maintenance
- **eval/baseline/scenarios_merged.jsonl** — Scenario definitions (locked)
- **eval/run_baseline.py** — Runner code (exit 2 handling)
- **.github/workflows/ci-quality.yml** — CI gate (warn-only mode)
- **eval_out_sprint3_2/** — Sprint 3.2 baseline results (created after first run)

---

## ❓ FAQ

**Q: What if a scenario is legitimately broken (not a classification issue)?**
A: Document as `expected_exit_code: 1` with reason "Command dependency missing" or "Known limitation". Mark in BACKLOG for future sprint.

**Q: How do we prevent scenario drift in the future?**
A: Add `eval/baseline/scenarios.changelog.md` tracking all scenario changes. Require changelog update + peer review for any scenario edits.

**Q: Should we test edge cases during this sprint?**
A: No. Phase 3.2 focuses on reducing VALIDATION failures only. Fuzz/edge-case testing is Phase 3.3.

---

## 🎬 Next Action

1. **Start Day 1** (AM): Extract top-10 failures
2. **Create branch**: `git checkout -b feat/phase3-2-batch1`
3. **Run command** (see Quick-Start above)
4. **Post summary** with findings + GitHub issues

**Estimated Duration**: 6 hours over 2 days
**Complexity**: Medium (manual testing + JSON edits)
**Risk**: Low (non-breaking; scenarios are versioned)

---

**Owner**: Phase 3.2 Sprint Lead
**Status**: Ready to execute
**Last Updated**: January 8, 2026
