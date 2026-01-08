# ✅ Phase 3.2 Professional Execution — Ready to Launch

**Status**: 🟢 **FULLY PREPARED**
**Created**: January 2025
**Duration**: 5 hours (Day 1 + Day 2)
**Target**: 85%+ pass-rate (from 73.6%)

---

## 📦 What You Have

### Core Execution Guides (8 Files, 60.9 KB)

| File | Purpose | Read Time |
|------|---------|-----------|
| **PHASE_3_2_QUICKSTART.md** | 🚀 Start here (30 sec) | 2 min |
| **PHASE_3_2_PRO_EXECUTION.md** | 📋 Detailed steps (full guide) | 15 min |
| **PHASE_3_2_TRIAGE_RESULTS.md** | 📝 Fill during Day 1 testing | — |
| PHASE_3_2_EXECUTION_PACKAGE.md | Overview + strategies | 10 min |
| PHASE_3_2_GIT_WORKFLOW.md | Git + PR details | 5 min |
| PHASE_3_2_READY.md | Executive summary | 3 min |
| PHASE_3_2_SPRINT_PLAN.md | Timeline + schedule | 8 min |
| PHASE_3_2_TOP10_TRIAGE.md | Failure patterns | 5 min |

### Guardrail Tools (3 Files, 14.9 KB)

| File | Purpose | When to Use |
|------|---------|-------------|
| **scenario_validator.py** | Enforce classification (SUCCESS/EXPECTED_FAIL/REAL_BUG) | Before commit |
| **command_safety_validator.py** | Block destructive CI commands | Before commit |
| **analyze_failures.py** | Extract top-10 + generate triage template | Day 1 start |

### Baseline Frozen

- **eval/baseline/scenarios_merged.jsonl**: 106 scenarios (version-controlled)
- **eval_out_check/baseline_results.json**: 73.6% (78/106 PASS)
- All deterministic, reproducible

---

## 🎯 The Two Guardrails (Mandatory)

### Guardrail #1: Classification (Non-Negotiable)

Every scenario fix MUST be classified as exactly ONE:

```
✅ SUCCESS        → exit_code = 0, pattern matches
✅ EXPECTED_FAIL  → exit_code = 2, error is intentional
✅ REAL_BUG       → code fix applied (rare)
```

**Validator**: `python tools/scenario_validator.py eval/baseline/scenarios_merged.jsonl`

### Guardrail #2: Command Safety (Non-Negotiable)

No dangerous commands allowed in CI baseline:

```
❌ FORBIDDEN: Remove-Item, del, rm, Set-ItemProperty, git push, ...
✅ SAFE: -WhatIf, -Smoke, -DryRun, read-only ops
```

**Validator**: `python tools/command_safety_validator.py eval/baseline/scenarios_merged.jsonl`

---

## 🚀 Quick Start (5 Minutes)

### Step 1: Read This (NOW)

Read → PHASE_3_2_QUICKSTART.md (2 min)

### Step 2: Branch (2 min)

```powershell
cd C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check
git switch -c feat/phase3-2-batch1
```

### Step 3: Analyze (1 min)

```powershell
python tools/analyze_failures.py
# → Generates list of top 10 failures
```

### Step 4: Test Top 10 (3-4 hours)

Follow PHASE_3_2_PRO_EXECUTION.md **Step 5** (Manual Testing)

For each scenario:
1. Load from JSON
2. Run command (use `-Smoke` if possible)
3. Capture exit code + output
4. Classify (SUCCESS/EXPECTED_FAIL/REAL_BUG)
5. Fill PHASE_3_2_TRIAGE_RESULTS.md

### Step 5: Fix & Validate (1-2 hours)

Follow PHASE_3_2_PRO_EXECUTION.md **Day 2** (Fix & Validate)

1. Update scenarios JSON
2. Run validators
3. Run pytest
4. Run baseline
5. Commit + Push

---

## 📊 Expected Results

### Current Baseline
```
73.6% (78 PASS, 28 FAIL)
```

### After Batch 1 (This Sprint)
```
Target: 76-78% (81-83 PASS, 23-25 FAIL)
Delta: +3-5 scenarios
Confidence: HIGH (all failures are exit code misclassification)
```

### Realistic 85%+ Path
```
Batch 1: 73.6% → 76-78%  (+2-5%)
Batch 2: 76-78% → 80-82% (+2-5%)
Batch 3: 80-82% → 85%+   (+3-5%)
Total: 3 weeks, 3 batches, 15 hours
```

---

## ✅ Quality Gates (Before Commit)

**Must Pass All**:

```powershell
# 1. Classification validation
python tools/scenario_validator.py eval/baseline/scenarios_merged.jsonl
# → Exit 0 = PASS

# 2. Command safety
python tools/command_safety_validator.py eval/baseline/scenarios_merged.jsonl
# → Exit 0 = PASS

# 3. Tests
pytest -q
# → All pass = PASS

# 4. Baseline
python -m eval.run_baseline --out eval_out_check --threshold 0.70
# → pass_rate >= 0.75 = PASS
```

**If ANY fails** → Do NOT commit. Debug first.

---

## 🔴 Anti-Patterns (NEVER DO)

```
❌ "Fake green" — Change expected_exit_code to match reality without investigating
❌ "Cargo cult" — Copy classification from similar scenario without testing
❌ "Ignore guardrails" — Skip validators and commit anyway
❌ "Lazy PRs" — No TRIAGE_RESULTS.md evidence
❌ "Dangerous fixes" — Add destructive commands to scenario definition
```

---

## 📖 Reading Guide

### If You Have 5 Minutes
→ Read: **PHASE_3_2_QUICKSTART.md**

### If You Have 30 Minutes
→ Read: **PHASE_3_2_QUICKSTART.md** + **PHASE_3_2_PRO_EXECUTION.md** (skip Day 2 details)

### If You Have 1 Hour (Recommended)
→ Read: **PHASE_3_2_QUICKSTART.md** + **PHASE_3_2_PRO_EXECUTION.md** + **PHASE_3_2_GIT_WORKFLOW.md**

### If You Have 2 Hours (Deep Dive)
→ Read All 8 guides in order (see table above)

---

## 🎓 What You'll Learn

- How to properly classify automation test failures
- How to ensure CI safety (no destructive commands)
- How to execute professional code changes with evidence
- How to write PR descriptions that sell changes
- How to estimate realistic pass-rate improvements

---

## 🏁 Next Steps

**Right Now**:
1. Read PHASE_3_2_QUICKSTART.md (2 min)
2. Read PHASE_3_2_PRO_EXECUTION.md (15 min)
3. Create branch: `git switch -c feat/phase3-2-batch1`

**Today (Day 1 — 3-4 hours)**:
1. Run `python tools/analyze_failures.py`
2. Manually test 10 scenarios
3. Fill PHASE_3_2_TRIAGE_RESULTS.md

**Tomorrow (Day 2 — 1-2 hours)**:
1. Apply fixes to scenarios JSON
2. Run all guardrails + tests
3. Commit + Push
4. Create PR with evidence

**After Merge**:
- Observe CI (3-5 runs) in warn-only mode
- If stable → Plan Batch 2
- If plateau → Defer to Phase 3.3

---

## 💬 Key Principles

1. **Classification is mandatory** — Every fix must be SUCCESS/EXPECTED_FAIL/REAL_BUG
2. **Guardrails are non-negotiable** — Validators must pass before commit
3. **Evidence over claims** — TRIAGE_RESULTS.md is your proof
4. **Realistic expectations** — 85%+ is achievable in 3 batches, not 1
5. **No "fake green"** — Real fixes only, not expectation changes

---

## 🆘 If You Get Stuck

| Problem | Solution |
|---------|----------|
| Don't know what to test | Read PHASE_3_2_TOP10_TRIAGE.md (failure patterns) |
| Not sure how to classify | Check PHASE_3_2_PRO_EXECUTION.md (Guardrail #1 section) |
| Validator fails | Review scenario JSON syntax (should be valid JSONL) |
| Commit rejected | Ensure guardrails pass + pytest passes |
| Pass-rate didn't improve | Your fixes may be "fake green" — retry with real classification |

---

## 📞 Questions?

Refer back to:
- **PHASE_3_2_QUICKSTART.md** — Start here
- **PHASE_3_2_PRO_EXECUTION.md** — Detailed steps
- **PHASE_3_2_GIT_WORKFLOW.md** — Git/PR help
- **PHASE_3_2_TOP10_TRIAGE.md** — Failure patterns

---

**Version**: 1.0
**Status**: ✅ READY TO LAUNCH
**Guardrails**: ✅ ENFORCED
**Documentation**: ✅ COMPLETE

🟢 **YOU ARE READY TO START**

→ Next: Read PHASE_3_2_QUICKSTART.md (2 min)
→ Then: `git switch -c feat/phase3-2-batch1`
