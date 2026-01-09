# Phase 4 Week 2 - Sprint Plan

**Date**: 2026-01-09
**Week 1 Status**: ✅ **COMPLETE & MERGED** (59.37% coverage, goal exceeded)
**Week 2 Target**: 65%+ coverage (+5.63 pp stretch goal)
**Status**: 🚀 **READY TO KICKOFF**

---

## 📈 Coverage Progression

```
Week 1 Result:   59.37% (target 55%, EXCEEDED +4.37 pp)
Week 2 Target:   65%+ (+5.63 pp stretch)
Week 3+ Goal:    75%+ (long-term vision)

Current Branch: main (merged from feat/phase4-wk1-coverage)
Next Branch:    feat/phase4-wk2-coverage
```

---

## 🎯 Week 2 Goals

| Metric | Target | Rationale |
|--------|--------|-----------|
| **Coverage** | 65%+ | +5.63 pp (achievable based on Week 1 velocity) |
| **Tests** | 60-80 | ROI-driven selection of high-value targets |
| **Pass Rate** | 98%+ | Continue Week 1 quality standard |
| **Modules Targeted** | 3-4 | High-untested code (similar strategy) |
| **PRs** | 1-2 | Weekly merge cadence |

---

## 🎓 Week 1 Lessons for Week 2

### ✅ What Worked
1. **ROI-driven selection**: Targeted 82.4% untested code → 71.74% tested
2. **Integration tests**: main() execution tests 400+ lines per test
3. **High-value tasks**: Task 4 achieved 0.54% per test (6-8x expected)
4. **Deterministic patterns**: ZIP timestamps, hash reproducibility
5. **Daily measurements**: Tracked coverage after each task

### 📊 Applied Week 2
- Continue ROI-driven module selection
- Favor integration tests (higher coverage per test)
- Measure daily and adjust if ROI drops below target
- Maintain 98%+ pass rate
- Document learnings after each task

---

## 🔍 High-Value Targets (Ranked by Untested Lines)

### Priority 1: `meta_governor_runner.py` (178 lines, **0% coverage**)
**Status**: 🚨 **HIGHEST PRIORITY**
- **Untested**: 178 / 178 (100%)
- **Size**: ~200 lines (manageable)
- **Type**: Multi-parameter orchestrator (runner, governor patterns)
- **ROI Estimate**: 0.70-0.90% per test (high)
- **Test Count**: 6-8 integration tests expected
- **Week 2 Recommendation**: START HERE (Tasks 5-6)

### Priority 2: `legal_render.py` (30 lines, 33% coverage)
**Status**: 🟡 **MEDIUM PRIORITY**
- **Untested**: 20 / 30 (66%)
- **Size**: ~30 lines (small)
- **Type**: Letter template renderer (PDF generation)
- **ROI Estimate**: 0.40-0.60% per test (medium)
- **Test Count**: 3-4 tests expected
- **Week 2 Recommendation**: Task 7 (if time permits)

### Priority 3: `tracing_integration_examples.py` (25 lines, 0% coverage)
**Status**: 🟡 **MEDIUM PRIORITY**
- **Untested**: 25 / 25 (100%)
- **Size**: ~25 lines (very small)
- **Type**: Example patterns (documentation code)
- **ROI Estimate**: 0.10-0.15% per test (low)
- **Test Count**: 2-3 tests expected
- **Week 2 Recommendation**: Task 8 (if high velocity)

### Priority 4: Remaining Modules (Partial Coverage)
**Status**: 🟢 **LOWER PRIORITY**
- `content_build.py`: 96 lines, ~60% coverage
- `errors.py`: 200 lines, ~56% coverage
- `case_pack.py`: 687 lines, ~44% coverage (improving after Week 1)
- **Week 2 Recommendation**: Analyze untested % after Tasks 5-6

---

## 📋 Week 2 Task Breakdown

### Task 5: `meta_governor_runner.py` Integration Tests (Target: +2.0-2.5%)
**Module**: src/meta_governor_runner.py (178 lines, 0% coverage)

**Key Functions to Test**:
- `main()` - Entry point (orchestrator pattern)
- CLI argument parsing (--input, --output flags)
- Multi-parameter validation
- Error handling (missing files, invalid configs)

**Estimated Tests**: 6-8
- Test 1: main() with valid input
- Test 2: main() with missing file (error path)
- Test 3: CLI argument validation
- Test 4: Invalid config handling
- Test 5: Output file generation
- Test 6: Integration flow (full orchestration)
- [Optional] Test 7-8: Edge cases

**Expected ROI**: 0.70-0.90% per test × 6-8 tests = **+4.2-7.2%**

**Confidence**: HIGH (similar to Task 4 ComplianceSnapshot)

---

### Task 6: `legal_render.py` Template Tests (Target: +0.40-0.60%)
**Module**: src/legal_render.py (30 lines, 33% coverage)

**Key Functions to Test**:
- Letter template rendering
- PDF generation (if reportlab available)
- Fallback handling (no reportlab)

**Estimated Tests**: 3-4
- Test 1: Template rendering with valid data
- Test 2: PDF generation flow
- Test 3: Missing template error handling

**Expected ROI**: 0.40-0.60% per test × 3-4 tests = **+1.2-2.4%**

**Confidence**: MEDIUM (depends on reportlab availability)

---

### Task 7: `tracing_integration_examples.py` Examples (Target: +0.10-0.15%)
**Module**: src/tracing_integration_examples.py (25 lines, 0% coverage)

**Key Functions to Test**:
- Example code patterns (documentation validation)
- Import verification

**Estimated Tests**: 2-3
- Test 1: Example imports work
- Test 2: Example patterns execute without error

**Expected ROI**: 0.10-0.15% per test × 2-3 tests = **+0.2-0.45%**

**Confidence**: LOW (documentation code, limited logic)

---

## 🚀 Week 2 Execution Plan

### Daily Breakdown

**Day 1 (Monday)**:
- [ ] Create branch: `feat/phase4-wk2-coverage`
- [ ] Analyze meta_governor_runner.py (depth analysis)
- [ ] Design Task 5 integration tests
- [ ] Create tests/test_meta_governor_runner_integration.py

**Day 2 (Tuesday)**:
- [ ] Run Task 5 tests (expect ~7 passing)
- [ ] Measure coverage (+2-2.5% expected)
- [ ] Fix any path/mock issues
- [ ] Document Task 5 completion

**Day 3 (Wednesday)**:
- [ ] Design Task 6: legal_render.py tests
- [ ] Create tests/test_legal_render_integration.py
- [ ] Run tests (expect 3-4 passing)
- [ ] Measure coverage (+0.4-0.6% expected)

**Day 4 (Thursday)**:
- [ ] Decision point: Continue or pivot?
  - If coverage < 65%: Continue to Task 7
  - If coverage ≥ 65%: Optional Task 7 or start Week 3 planning

**Day 5 (Friday)**:
- [ ] Task 7 (optional): tracing_integration_examples.py
- [ ] Create comprehensive Week 2 report
- [ ] Prepare PR for merge
- [ ] Planning for Week 3

---

## 📊 Week 2 Success Criteria

| Criterion | Target | Status |
|-----------|--------|--------|
| Coverage | 65%+ | 🎯 Primary goal |
| Tests | 60-80 | 🎯 Secondary goal |
| Pass Rate | 98%+ | 🎯 Quality gate |
| High-value modules | 3-4 | 🎯 Strategy goal |
| No regressions | 0 failures | 🎯 Quality gate |
| Documentation | Complete | 🎯 Process goal |

---

## 🛠️ Technical Setup

### Branch Strategy
```bash
# Create Week 2 branch
git switch main
git pull
git switch -c feat/phase4-wk2-coverage
```

### Test File Templates
```python
# Task 5: meta_governor_runner tests
tests/test_meta_governor_runner_integration.py (6-8 tests)

# Task 6: legal_render tests
tests/test_legal_render_integration.py (3-4 tests)

# Task 7: tracing examples tests
tests/test_tracing_integration_examples.py (2-3 tests)
```

### Commit Pattern
```bash
# After Task 5
git commit -m "test(coverage): wk2 task5 - meta_governor_runner integration tests"

# After Task 6
git commit -m "test(coverage): wk2 task6 - legal_render template tests"

# Week 2 summary
git commit -m "docs(phase4): week 2 sprint complete - 65%+ coverage achieved"
```

---

## 📈 Projected Coverage Timeline

```
Day 1 (Planning):   59.37% (baseline)
Day 2 (Task 5):     61-63% (Task 5: +1.5-3.5% potential)
Day 3 (Task 6):     62-64% (Task 6: +0.4-1.5% potential)
Day 4 (Decision):   64-65% (evaluate vs 65% target)
Day 5 (Task 7?):    64-65% (optional, minimal impact)

Target: 65%+ by Friday EOD
```

---

## ⚠️ Risk Management

### Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|-----------|
| Task 5 ROI < 2% | Miss 65% target | Pivot to different module selection |
| Task 6 reportlab missing | Cannot test PDF | Mock reportlab, test fallback |
| Pre-commit failures | Delay commits | Run pre-commit early and often |
| Test flakiness | Retesting overhead | Use tmp_path, monkeypatch consistently |
| Coverage not increasing | Wrong targets | Daily measurement & early pivot |

### Decision Points

**After Task 5 (Coverage = ~61%)**:
- IF coverage ≥ 61%: Continue to Task 6 ✅
- IF coverage < 61%: Re-analyze target selection ⚠️

**After Task 6 (Coverage = ~62-64%)**:
- IF coverage ≥ 62%: Ready for optional Task 7 ✅
- IF coverage = 64.5%+: Can stop, Task 7 optional 🎯
- IF coverage < 62%: Investigate blockers ⚠️

**By Friday EOD**:
- IF coverage ≥ 65%: SPRINT SUCCESS 🎉
- IF coverage 62-65%: PARTIAL SUCCESS 🎯
- IF coverage < 62%: PIVOT REQUIRED (Week 3) ⚠️

---

## 📝 Documentation Checklist

### Required Documents
- [ ] PHASE_4_WK2_TASK5_COMPLETE.md (after Task 5)
- [ ] PHASE_4_WK2_TASK6_COMPLETE.md (after Task 6)
- [ ] PHASE_4_WK2_SPRINT_COMPLETE.md (Friday EOD)
- [ ] PHASE_4_WK2_COMPLETION_CHECKLIST.md (Friday EOD)

### Optional Documents
- [ ] PHASE_4_WK2_TASK7_COMPLETE.md (if Task 7 executed)
- [ ] Week 2 Coverage Progression Chart (if needed)

---

## 🎯 Week 2 Commits

```
Commit 1: test(coverage): wk2 task5 - meta_governor_runner integration tests
Commit 2: docs(phase4): wk2 task5 complete - coverage update
Commit 3: test(coverage): wk2 task6 - legal_render template tests
Commit 4: docs(phase4): week 2 sprint complete - 65%+ coverage achieved
Commit 5: docs(phase4): wk2 completion checklist & final report
```

---

## 🔗 Related PRs & Issues

### Previous Week
- ✅ PR #22: MERGED (Tasks 1-2)
- ✅ PR #23: MERGED (Tasks 3-4)

### Week 2 PR
- 🚀 PR #24 (planned): Tasks 5-6 (and optional 7)

### Known Issues to Address
- ℹ️ ErrorContext bug in src/case_pack.py (separate PR after Week 2)

---

## 📊 Success Metrics

### Coverage Goals
- **Primary**: 65%+ ✅
- **Stretch**: 70%+ 🚀
- **Baseline (Week 1)**: 59.37%

### Quality Goals
- **Pass Rate**: 98%+ ✅
- **Regressions**: 0 ✅
- **Documentation**: Complete ✅

### Velocity Goals
- **Tests/Week**: 60-80 ✅
- **ROI/Test**: 0.30%+ average ✅
- **High-value tasks**: 3-4 ✅

---

## 🚀 Next Steps (THIS WEEK)

1. ✅ **Merge Week 1 PRs** (DONE)
2. ✅ **Verify coverage on main** (DONE - 59.37%)
3. 🔄 **Create feat/phase4-wk2-coverage branch**
4. 🔄 **Start Task 5: meta_governor_runner.py**
5. 🔄 **Daily coverage tracking**

---

**Status**: Ready to kickoff Week 2 sprint! 🚀
**Branch**: feat/phase4-wk2-coverage (ready to create)
**Target**: 65%+ coverage (+5.63 pp stretch goal)
**Confidence**: HIGH (validated strategy, proven velocity)
