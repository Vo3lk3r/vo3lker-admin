# 🚀 Phase 3.2 Quick Start Card

**Time**: 30 seconds to read. 5 hours to execute.

---

## RIGHT NOW (5 min)

```powershell
cd C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check
git switch -c feat/phase3-2-batch1
python tools/analyze_failures.py
```

---

## The 2 Guardrails (Non-Negotiable)

### ✅ Guardrail #1: Classification
Every fix = ONE class:
- **SUCCESS** (exit 0, pattern matches)
- **EXPECTED_FAIL** (exit 2, error intended)
- **REAL_BUG** (code fix needed)

Check: `python tools/scenario_validator.py eval/baseline/scenarios_merged.jsonl`

### ✅ Guardrail #2: Command Safety
No dangerous commands in CI:
- ❌ `Remove-Item`, `del`, `rm`
- ❌ `Set-ItemProperty`
- ❌ `git push` (without `--dry-run`)

Check: `python tools/command_safety_validator.py eval/baseline/scenarios_merged.jsonl`

---

## Day 1 (3-4 hours): Triage

For each of 10 failing scenarios:

1. **Load scenario** from JSON
2. **Run command** manually (use `-Smoke` if available)
3. **Capture** exit code + output
4. **Classify** → SUCCESS / EXPECTED_FAIL / REAL_BUG
5. **Document** in `PHASE_3_2_TRIAGE_RESULTS.md`

---

## Day 2 (1-2 hours): Fix & Validate

```powershell
# For each scenario:
$scenario.expected.exit_code = [actual_exit]  # SUCCESS/EXPECTED_FAIL
$scenario.expected.contains = @(...)  # Add error pattern
$scenario.meta.classification = "SUCCESS"  # Guardrail #1

# Validate
python tools/scenario_validator.py eval/baseline/scenarios_merged.jsonl
python tools/command_safety_validator.py eval/baseline/scenarios_merged.jsonl
pytest -q
python -m eval.run_baseline --out eval_out_check

# Commit (with classification summary!)
git commit -m "feat(p3-2): batch1 + classification"
git push -u origin feat/phase3-2-batch1
```

---

## Success Criteria

| Item | Status |
|------|--------|
| 10 scenarios classified | ⏳ |
| Guardrail #1 PASS | ⏳ |
| Guardrail #2 PASS | ⏳ |
| pytest PASS | ⏳ |
| Baseline > 75% | ⏳ |
| PR with evidence | ⏳ |

---

## Realistic Outcome

```
Current:    73.6% (78 PASS)
After Batch 1: 76-78% (81-83 PASS)  ← This sprint
After Batch 2: 80%+ (85+ PASS)       ← Next sprint
After Batch 3: 85%+ (90+ PASS)       ← Final push
```

**If plateau** → Mark P2, defer to Phase 3.3

---

## Critical Files

| File | Purpose |
|------|---------|
| `PHASE_3_2_PRO_EXECUTION.md` | Full detailed guide (read once) |
| `PHASE_3_2_TRIAGE_RESULTS.md` | Fill during Day 1 (template) |
| `tools/scenario_validator.py` | Guardrail #1 (run before commit) |
| `tools/command_safety_validator.py` | Guardrail #2 (run before commit) |
| `tools/analyze_failures.py` | Auto-extract top 10 (run once) |

---

## Keywords (for searching back)

- Phase 3.2 Pro
- Guardrails
- Classification (SUCCESS/EXPECTED_FAIL/REAL_BUG)
- Command Safety
- Triage
- 85%+ planning
- Batch strategy

---

🟢 **READY TO START**

Next: `git switch -c feat/phase3-2-batch1`
