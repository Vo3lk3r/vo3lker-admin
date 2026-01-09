# 🚀 WEEK 2 QUICK START GUIDE

**Date**: 2026-01-09
**Status**: Ready to execute
**Target**: 65%+ coverage (+5.63 pp)

---

## ⚡ Quick Links

- 📊 [Sprint Plan](PHASE_4_WK2_SPRINT_PLAN.md) — Full week 2 strategy
- 📈 [Status Report](PHASE_4_COMPREHENSIVE_STATUS.md) — Week 1 results + Week 2 setup
- 🔗 [Transition Report](PHASE_4_WEEK1_TO_WEEK2_TRANSITION.md) — Week 1→2 summary
- 📝 [Main Branch](https://github.com/Vo3lk3r/vo3lker-admin) — 59.37% coverage achieved

---

## 🎯 Week 2 Mission

**Goal**: Increase coverage from 59.37% → 65%+ (+5.63 pp)

**Strategy**:
1. Target meta_governor_runner.py (178 lines, 0% coverage) → Task 5
2. Target legal_render.py (30 lines, 33% coverage) → Task 6
3. Optional: tracing_integration_examples.py (25 lines, 0% coverage) → Task 7

**Timeline**: 5 days (Monday-Friday)

---

## 📋 Daily Tasks

### Day 1 (Monday): Analysis & Design
```bash
# 1. Analyze meta_governor_runner.py
#    - Read entire file (178 lines)
#    - Identify main functions & orchestration patterns
#    - Understand CLI arguments & error handling

# 2. Design Task 5 tests
#    - 6-8 integration tests estimated
#    - Focus on main() execution
#    - Cover happy path + error paths
```

**Expected**: Task 5 test file designed, ready for implementation

### Day 2 (Tuesday): Task 5 Implementation
```bash
# 1. Create: tests/test_meta_governor_runner_integration.py
# 2. Implement: 6-8 tests
# 3. Run: pytest tests/test_meta_governor_runner_integration.py -v
# 4. Measure: Coverage impact (target: +2.0-2.5%)
# 5. Commit: "test(coverage): wk2 task5 - meta_governor_runner tests"
```

**Expected**: +2.0-2.5% coverage, 215+ total passing tests

### Day 3 (Wednesday): Task 6 Design & Implementation
```bash
# 1. Analyze legal_render.py
# 2. Design Task 6 tests (3-4 tests)
# 3. Create: tests/test_legal_render_integration.py
# 4. Run tests & measure coverage (target: +0.4-0.6%)
# 5. Commit: "test(coverage): wk2 task6 - legal_render tests"
```

**Expected**: +0.4-0.6% coverage, 220+ total passing tests

### Day 4 (Thursday): Decision & Optional Task 7
```bash
# Decision Point:
# - If coverage >= 62.5%: Sprint success, optional Task 7
# - If coverage < 62.5%: Re-evaluate targets

# Optional Task 7: tracing_integration_examples.py
# - 2-3 small tests
# - +0.1-0.2% impact
# - Skip if not needed
```

**Expected**: Coverage 62.5%+ achieved

### Day 5 (Friday): Documentation & PR
```bash
# 1. Create: PHASE_4_WK2_TASK5_COMPLETE.md
# 2. Create: PHASE_4_WK2_TASK6_COMPLETE.md
# 3. Create: PHASE_4_WK2_SPRINT_COMPLETE.md
# 4. Final coverage check & documentation
# 5. Create PR #24 for merge
```

**Expected**: Week 2 complete, ready to merge, 65%+ coverage

---

## 🎓 Key Patterns (From Week 1)

### Test Structure
```python
# Integration test pattern (proven to work!)
def test_main_integration_happy_path(tmp_path, monkeypatch):
    # Setup: Create mock inputs
    # Mock: sys.argv, _project_root()
    # Execute: main() via monkeypatched args
    # Assert: Verify outputs in tmp_path
```

### Coverage Measurement
```bash
# Daily check (takes ~20 seconds)
pytest -q --cov=src --cov-report=term-missing --basetemp .pytest_tmp

# Look for: TOTAL X Y Z%
# Compare with previous day to track progress
```

### Git Workflow
```bash
# After each task
git add tests/test_*.py PHASE_4_WK2_TASK*.md
git commit -m "test(coverage): wk2 taskN - [description]"
git push

# Daily push keeps branch updated
```

---

## 🎯 Success Criteria (Week 2)

| Metric | Target | Go/No-Go |
|--------|--------|----------|
| Coverage | 65%+ | 🎯 Primary |
| Tests | 60-80 | ✅ Secondary |
| Pass Rate | 98%+ | 🎯 Quality |
| Tasks | 2-3 | ✅ Scope |
| Docs | 4 files | ✅ Process |

**Win Conditions**:
- ✅ Coverage ≥ 65% → SUCCESS 🎉
- ⚠️ Coverage 62-65% → PARTIAL (pivot for Week 3)
- ❌ Coverage < 62% → REASSESS (investigate blockers)

---

## 🔍 Target Module Details

### Task 5: meta_governor_runner.py (PRIORITY #1)
```python
# File: src/meta_governor_runner.py
# Lines: 178 (0% coverage - 100% untested!)
# Type: Orchestrator/runner pattern

# Main functions to test:
- main()              # Entry point
- CLI argument parsing # --input, --output, flags
- Error handling      # Missing files, invalid configs
```

**Test Strategy**:
- Test 1: Happy path (valid inputs)
- Test 2: Missing file error
- Test 3: CLI argument validation
- Test 4: Invalid config error
- Test 5: Output file generation
- Test 6: Full orchestration flow
- [Optional] Tests 7-8: Edge cases

**Expected ROI**: 0.70-0.90% per test = **+4.2-7.2% total**

### Task 6: legal_render.py (PRIORITY #2)
```python
# File: src/legal_render.py
# Lines: 30 (33% coverage - 20 untested)
# Type: Template renderer

# Main functions to test:
- Letter template rendering
- PDF generation (if reportlab)
- Fallback handling
```

**Test Strategy**:
- Test 1: Valid template rendering
- Test 2: PDF generation flow
- Test 3: Missing template error
- [Optional] Test 4: Fallback handling

**Expected ROI**: 0.40-0.60% per test = **+1.2-2.4% total**

---

## 🛠️ Setup Commands

### Start Week 2 Work
```bash
# Verify you're on week 2 branch
git branch -v

# Should show: feat/phase4-wk2-coverage (origin/feat/phase4-wk2-coverage)

# If not, switch:
git switch feat/phase4-wk2-coverage
git pull
```

### Create Test File
```bash
# Example for Task 5
touch tests/test_meta_governor_runner_integration.py

# Copy pattern from Week 1:
# - tests/test_compliance_snapshot_integration.py (good template)
# - tests/test_case_pack_errorcontext_exitcodes.py (good template)
```

### Run Tests
```bash
# Full test suite
pytest tests/test_meta_governor_runner_integration.py -v

# With coverage
pytest -q --cov=src --cov-report=term-missing --basetemp .pytest_tmp

# Single test
pytest tests/test_meta_governor_runner_integration.py::TestMyClass::test_method -v
```

### Commit & Push
```bash
# Pre-commit check
pre-commit run --files tests/test_*.py PHASE_4_WK2_TASK*.md

# Add & commit
git add tests/test_*.py PHASE_4_WK2_TASK*.md
git commit -m "test(coverage): wk2 taskN - [description]"

# Push
git push
```

---

## ⚠️ Common Issues & Solutions

### Issue: Import Error in Tests
```python
# Error: ModuleNotFoundError: No module named 'src'

# Solution: Add to conftest.py (already done)
import sys
sys.path.insert(0, str(repo_root))
```

### Issue: Mock _project_root() Not Working
```python
# Solution: Use monkeypatch correctly
def test_something(monkeypatch):
    monkeypatch.setattr('src.meta_governor_runner._project_root', lambda: Path('/tmp'))
```

### Issue: Pre-commit Hook Failures
```bash
# Solution: Run pre-commit before git add
pre-commit run --files [filename]

# Fixes trailing whitespace & end-of-file automatically
```

### Issue: Coverage Not Increasing
```bash
# Verify test is actually running
pytest tests/test_*.py -v  # Check output

# Check coverage details
pytest --cov=src.module_name --cov-report=term-missing
```

---

## 📊 Progress Tracking

### Daily Log Template
```markdown
## Day N (Day_name)

### Morning (9am)
- [ ] Task analysis complete
- [ ] Design approved
- Coverage: XX.XX%

### Afternoon (3pm)
- [ ] Tests implemented
- [ ] Tests passing
- Coverage: XX.XX%

### Evening (5pm)
- [ ] Committed & pushed
- [ ] Pre-commit passed
- Final Coverage: XX.XX%
```

### Copy Template Daily
Keep track of daily progress in PHASE_4_WK2_DAILY_LOG.md

---

## 🎯 Next Steps (Start Now!)

1. ✅ **Verify Setup**
   ```bash
   git switch feat/phase4-wk2-coverage
   git log --oneline -3
   # Should show: week 2 commits
   ```

2. ✅ **Read Sprint Plan**
   - Open: PHASE_4_WK2_SPRINT_PLAN.md
   - Understand: 5-day breakdown
   - Note: Target modules

3. ✅ **Day 1: Start with meta_governor_runner.py**
   ```bash
   # Open file
   code src/meta_governor_runner.py

   # Read entire file (178 lines, quick read)
   # Take notes on:
   # - main() function structure
   # - CLI arguments
   # - Error handling paths
   ```

4. ✅ **Create Test Plan**
   - List 6-8 test scenarios
   - Identify happy path + error paths
   - Start implementation

---

## 💡 Success Tips

1. **Momentum**: Keep commits small & daily (easier to track)
2. **Measurement**: Check coverage daily (enables quick pivoting)
3. **Communication**: Update this document with daily progress
4. **Focus**: One task at a time (no multitasking)
5. **Documentation**: Write task completion immediately after

---

## 📞 Key Resources

| Resource | Location |
|----------|----------|
| Sprint Plan | PHASE_4_WK2_SPRINT_PLAN.md |
| Status Report | PHASE_4_COMPREHENSIVE_STATUS.md |
| Week 1 Learnings | PHASE_4_WEEK1_TO_WEEK2_TRANSITION.md |
| Test Templates | tests/test_compliance_snapshot_integration.py |
| Git History | `git log --oneline` |

---

## 🚀 Go Time!

**Week 2 is ready to start.**

**Target**: 65%+ coverage
**Confidence**: HIGH
**Next Step**: Analyze meta_governor_runner.py (Task 5)

Let's make it happen! 💪

---

**Generated**: 2026-01-09
**Branch**: feat/phase4-wk2-coverage
**Status**: READY FOR EXECUTION
