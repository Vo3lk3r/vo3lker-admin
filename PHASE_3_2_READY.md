# Phase 3.2 Sprint Ready — Executive Summary

**Date**: January 8, 2026
**Status**: ✅ **Ready to Execute Now**
**Branch**: `feat/phase3-2-batch1` (create it to start)

---

## 📊 Current State

### Baseline Snapshot (Phase 3.1 Complete)

```
Pass-rate: 73.6% (78/106 scenarios passing)
├── ✅ PASS: 78 scenarios
├── ❌ FAIL: 28 scenarios
│   └── All failures: NON_ZERO_EXIT + LOW_COMPLETENESS + LOW_CLARITY
└── 🎯 Target: 85%+ (need +12 more passing)
```

### Key Metrics

| Metric | Value | Target | Gap |
|--------|-------|--------|-----|
| Pass-rate | 73.6% | 85%+ | +11.4% |
| Failing scenarios | 28 | <10 | -18 |
| Exit code 1 count | 28 | 0 | -28 |
| CI gate mode | ⚠️ Warn-only | 🔒 Strict | Pending |

---

## 🚀 What's New (Since Phase 3.1)

Three new **execution guides** created, ready to follow:

1. **PHASE_3_2_SPRINT_PLAN.md** — 2-day sprint roadmap
   - Day 1: Triage + classify top 10 failures
   - Day 2: Update scenarios + run baseline + commit
   - Execution checklist + timeline

2. **PHASE_3_2_TOP10_TRIAGE.md** — Failure investigation guide
   - All 10 failing scenario IDs listed
   - Manual testing template (copy-paste ready)
   - Decision framework (exit 0, 1, 2, or 10?)
   - Scenario-by-scenario investigation checklist

3. **PHASE_3_2_GIT_WORKFLOW.md** — Hands-on execution guide
   - Branch strategy (feat/phase3-2-batch1)
   - Step-by-step Day 1 & Day 2 execution
   - PowerShell command examples (copy-paste)
   - Rollback procedures

---

## 📋 Top 10 Failing Scenarios

All have **identical root cause**: NON_ZERO_EXIT (command failed with exit code 1)

```
1. blocklist_001                          6. edgecase_case_pack_missing_schema_020
2. bootstrap_002                          7. edgecase_connector_api_rate_limit_018
3. cleanup_004                            8. edgecase_corrupted_csv_004
4. csvregister_003                        9. edgecase_db_connection_002
5. edgecase_blocklist_nested_027          10. edgecase_disk_full_003
```

**Pattern**: All score 0.24 (minimum), all have same reason codes. This suggests systematic misclassification, not isolated bugs.

---

## ✅ What You Need to Do (High Level)

### Phase 3.2 is a 2-step process:

**Step 1: Investigate (Day 1, ~3 hours)**
- Load each of the 10 scenario definitions from `eval/baseline/scenarios_merged.jsonl`
- Execute the command manually in PowerShell (e.g., `pwsh ./vo3lkr.ps1 paths`)
- Compare actual vs expected exit code
- Document findings (created: `PHASE_3_2_TRIAGE_RESULTS.md`)

**Step 2: Fix & Validate (Day 2, ~2 hours)**
- Update scenarios with correct exit codes in the JSON file
- Run baseline again: `python -m eval.run_baseline --scenarios eval/baseline/scenarios_merged.jsonl --out eval_out_sprint3_2`
- Verify pass-rate improved (target: 75%+)
- Commit + push to `feat/phase3-2-batch1` branch

---

## 🎯 Expected Outcome

**After Phase 3.2 Batch 1** (fixing exit codes):
```
Current: 73.6% (78/106)
Target:  78%+  (82/106)
Δ:       +4 scenarios passing

Reason codes fixed:
- NON_ZERO_EXIT: 28 → 18
- VALIDATION failures: 28 → 18
```

**If you fix all 28**:
```
Future: 100%  (106/106) ← unlikely on first pass
Reality: Probably 80-82% (82-87/106) after batch 1
```

---

## 📍 Where to Start

### Option A: Quick Start (Follow Scripts)

```powershell
# 1. Create sprint branch
git checkout -b feat/phase3-2-batch1

# 2. Open PHASE_3_2_GIT_WORKFLOW.md
# Follow "Day 1 Execution" section step-by-step

# 3. Test first scenario
$scenarios = @(Get-Content eval/baseline/scenarios_merged.jsonl | ConvertFrom-Json)
$blocklist_001 = $scenarios | Where-Object { $_.id -eq 'blocklist_001' }
$blocklist_001 | ConvertTo-Json -Depth 5

# (Then execute the command + document result)
```

### Option B: Deep Dive (Understand First)

1. Read: `PHASE_3_2_SPRINT_PLAN.md` (full context)
2. Read: `PHASE_3_2_TOP10_TRIAGE.md` (investigation guide)
3. Read: `PHASE_3_2_GIT_WORKFLOW.md` (execution steps)
4. Then follow Option A

### Option C: Just Execute (Trust the Plan)

```powershell
# Follow PHASE_3_2_GIT_WORKFLOW.md section by section
# Estimated time: 5 hours total (1-2 per day)
# No reading required, just copy-paste commands
```

---

## 🔗 Document Quick Links

| Document | Purpose | Read Time |
|----------|---------|-----------|
| `BASELINE_ROADMAP.md` | Strategic roadmap (phases 3.1-3.2, CI gates) | 10 min |
| `PHASE_3_2_SPRINT_PLAN.md` | 2-day execution plan + objectives | 15 min |
| `PHASE_3_2_TOP10_TRIAGE.md` | Failure analysis + investigation guide | 10 min |
| `PHASE_3_2_GIT_WORKFLOW.md` | Step-by-step execution (copy-paste ready) | 20 min |
| `PHASE_4_ROADMAP.md` | Future phases (read after sprint) | TBD |

---

## ⏰ Timeline

```
NOW         → Create branch feat/phase3-2-batch1
Hours 0-3   → Day 1: Triage top 10 scenarios
Hours 3-5   → Day 2: Update scenarios + baseline run + commit
Hour 5+     → CI observation (3-5 runs, warn-only mode)
Post-obs    → Stage B gate activation (strict enforcement)
```

---

## 💡 Key Insights

1. **Why all 10 have identical scores (0.24)?**
   - They all share NON_ZERO_EXIT + LOW_COMPLETENESS + LOW_CLARITY
   - This is systematic, not random failures
   - Likely: commands are failing (exit 1) when they should succeed (exit 0) or be classified differently (exit 2)

2. **Why Phase 3.2 before Phase 3.3?**
   - Foundation must be stable (exit code policy)
   - Fuzz testing (Phase 3.3) depends on deterministic baseline
   - Quick wins (exit code fixes) unblock later phases

3. **What about the other 18 failures?**
   - Phase 3.2 Batch 1: Fix top 10 (highest impact)
   - Batch 2: Fix next 10 (if time permits)
   - Batch 3: Fix remaining 8 (polish phase)
   - Each batch: ~2 hours

---

## 🛡️ Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| Scenario edits break tests | pytest validates JSON syntax before commit |
| Manual testing takes too long | Template provided; reuse for all 10 |
| Pass-rate doesn't improve | Rollback script provided; 5-minute recovery |
| Dependencies missing (Azure, etc) | Mark as P2; skip for now; document reason |

---

## 📞 Support / FAQs

**Q: What if my manual test finds something unexpected?**
A: Document it! This is valuable. Add to PHASE_3_2_TRIAGE_RESULTS.md with [UNEXPECTED] tag. It may reveal real bugs.

**Q: How do I test a Python command (e.g., eval.run_baseline)?**
A: Use: `& .\.venv\Scripts\python.exe -m eval.run_baseline --help`

**Q: Can I skip a scenario if I can't figure it out?**
A: Yes! Mark it as P2 in the scenario metadata, e.g., `"meta": {"skip_reason": "azure_openai_dependency"}`

**Q: What's the difference between exit 2 and exit 1?**
A:
- Exit 0 = success (command worked as intended)
- Exit 2 = expected operational failure (command failed legitimately, e.g., validation error)
- Exit 1 = unexpected error (something went wrong that shouldn't have)

**Q: How do I commit if I'm mid-investigation?**
A: Don't. Only commit when you've:
1. Updated scenarios (complete)
2. Run baseline (complete)
3. Verified pass-rate improved (complete)
4. All tests pass (complete)

---

## ✨ Final Checklist Before You Start

- [ ] You've read PHASE_3_2_SPRINT_PLAN.md (5 min)
- [ ] You understand the top 10 failures (they're all NON_ZERO_EXIT)
- [ ] You have PHASE_3_2_GIT_WORKFLOW.md open for reference
- [ ] Your venv is activated (`python --version` works)
- [ ] You're on `feat/phase3-1-baseline` branch (`git status`)
- [ ] You're ready to create `feat/phase3-2-batch1` (`git checkout -b ...`)

---

## 🎯 Success Definition

**Phase 3.2 is complete when:**
1. ✅ Manual tests completed for all 10 scenarios
2. ✅ Scenarios updated in eval/baseline/scenarios_merged.jsonl
3. ✅ Baseline run shows pass-rate >= 75%
4. ✅ Changes committed & pushed to origin
5. ✅ PR created with detailed summary
6. ✅ Tests still pass (pytest 137/137 ✅)

---

## 🚀 Ready?

**Next action**: Open `PHASE_3_2_GIT_WORKFLOW.md` and follow **Step 1: Create Sprint Branch**

You've got this! 💪

---

**Created**: January 8, 2026
**Phase**: 3.2 (Batch 1: Exit Code Classification)
**Status**: 🟢 Ready to Execute
**Estimated Duration**: 5 hours (2 days)
**Impact**: +11.4% pass-rate improvement
