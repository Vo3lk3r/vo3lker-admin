# Coverage Thresholds & Strategy — Stage B.3

**Date**: 2026-01-09
**Current Coverage**: 47.89%
**Target (Long-term)**: 70%+
**Test Count**: 132/132 passing
**Status**: ✅ BASELINE ESTABLISHED

---

## Current Coverage Summary

### By Module (Top 10)

| Module | Statements | Coverage | Priority |
|--------|-----------|----------|----------|
| `src/agents/base.py` | 110 | 100% ✅ | Done |
| `src/agent_orchestrator.py` | 125 | 90.4% | High |
| `src/hash_cache.py` | 94 | 94.7% | Done |
| `src/tracing.py` | 58 | 89.7% | Medium |
| `src/config.py` | 68 | 85.3% | Medium |
| `src/evidence.py` | 49 | 81.6% | Medium |
| `src/ssot_csv.py` | 16 | 81.3% | Low |
| `src/shared_state.py` | 122 | 71.3% | Low |
| `src/deterministic_parallel.py` | 11 | 72.7% | Low |
| `src/compliance/inventory.py` | 42 | 83.3% | Medium |

### Low Coverage Modules (< 50%)

| Module | Statements | Coverage | Reason |
|--------|-----------|----------|--------|
| `src/case_pack.py` | 687 | 39.7% | ⚠️ Complex case packing logic (Phase 4+) |
| `src/compliance_snapshot.py` | 460 | 17.6% | ⚠️ Advanced snapshot generation (Phase 4+) |
| `src/automation.py` | 130 | 61.5% | ⚠️ Heavy CLI integration testing needed |
| `src/content_build.py` | 96 | 60.4% | ⚠️ Optional reporting feature (Phase 4+) |
| `src/meta_governor_runner.py` | 178 | 0.0% | ⚠️ Not in scope (external module) |
| `src/tracing_integration_examples.py` | 25 | 0.0% | ℹ️ Example code (intentional) |
| `src/errors.py` | 200 | 56.0% | ⚠️ Error path testing needed |
| `src/legal_render.py` | 30 | 33.3% | ⚠️ Optional PDF rendering (Phase 4+) |
| `src/paths.py` | 21 | 33.3% | ⚠️ Path resolution helpers (Phase 4+) |

---

## Coverage Goals by Phase

### Phase 3 (Current: Batch1 + CI Hardening)
**Target**: >= 45% (baseline established)
**Status**: ✅ **ACHIEVED (47.89%)**

- ✅ Core automation modules: >= 70% (agents, hash_cache, config, tracing)
- ✅ Agent orchestration: 90.4% (comprehensive tests)
- ✅ Error handling: >= 50% (enough for production errors)
- ⚠️ Case packing & compliance: < 50% (OK for Phase 3, full coverage in Phase 4)

### Phase 4 (Planned: Advanced Features)
**Target**: >= 65%

- [ ] case_pack.py: 39.7% → 75% (full suite)
- [ ] compliance_snapshot.py: 17.6% → 80% (complete testing)
- [ ] automation.py: 61.5% → 85% (CLI coverage)
- [ ] error_handling: 56% → 80% (exception paths)

### Phase 5+ (Long-term)
**Target**: >= 75%

- [ ] All core modules: >= 80%
- [ ] Optional features: >= 70% (legal_render, content_build)
- [ ] Remove untested stubs: meta_governor_runner, *_example.py

---

## Enforcing Coverage in CI

### Current Setup (verify.yml)

```yaml
- name: Coverage Report
  run: |
    pytest -q --cov=src --cov-report=term-missing --cov-report=xml --basetemp .pytest_tmp
```

**Action**: Runs coverage; **no enforcement** (informational)

### Recommended Upgrade (Phase 4)

```yaml
- name: Coverage Check
  run: |
    pytest -q --cov=src --cov-report=term-missing --cov-report=xml --basetemp .pytest_tmp
    python -m coverage report --fail-under=45 --precision=2  # Fail if below 45%
```

### Threshold Roadmap

| Phase | Min Threshold | Break | Timeline |
|-------|---------------|-------|----------|
| Phase 3 | 45% | Warn | Current |
| Phase 4 | 50% | Fail | Planned |
| Phase 5 | 60% | Fail | Future |
| Phase 6 | 70% | Fail | Long-term |

---

## Local Testing & Development

### Run Coverage Locally

```bash
pytest -q --cov=src --cov-report=term-missing --cov-report=xml --basetemp .pytest_tmp
```

### View Coverage Report

**Terminal Summary** (from stdout):
```
TOTAL    2535   1321  47.89%
```

**HTML Report** (optional):
```bash
coverage html
open htmlcov/index.html
```

### Focus on Specific Module

```bash
pytest tests/ --cov=src.case_pack --cov-report=term-missing
```

### Incremental Testing

```bash
# Run only changed tests
pytest tests/test_case_pack.py -v --cov=src.case_pack
```

---

## Known Gaps & Remediation

### High-Impact (Phase 4)

1. **case_pack.py** (687 statements, 39.7% coverage)
   - Issue: Large module with many code paths
   - Priority: HIGH (used in production workflows)
   - Target: 75% (add tests for zip creation, manifest generation)

2. **compliance_snapshot.py** (460 statements, 17.6% coverage)
   - Issue: Advanced date range filtering, archive operations
   - Priority: MEDIUM (used in compliance workflows)
   - Target: 80% (add edge case tests)

3. **automation.py** (130 statements, 61.5% coverage)
   - Issue: Missing CLI argument coverage, error handling
   - Priority: HIGH (public-facing automation)
   - Target: 85% (add integration tests)

### Medium-Impact (Phase 5+)

- **errors.py**: Expand exception class testing (56% → 80%)
- **legal_render.py**: PDF rendering tests (33% → 70%, optional)

### Low-Impact (Non-blocking)

- **meta_governor_runner.py**: External module (intentional 0%)
- **tracing_integration_examples.py**: Example code (intentional 0%)

---

## Acceptance Criteria (Stage B.3)

- ✅ Coverage baseline established (47.89%)
- ✅ Phase 3 target achieved (>= 45%)
- ✅ Low-coverage modules documented with remediation
- ✅ Threshold strategy defined (45% Phase 3 → 70% Phase 6)
- ✅ CI enforcement planned (--fail-under in Phase 4)
- ✅ Local reproduction verified (pytest + coverage)

---

## Next Steps

### Immediate (Stage B done)
- [ ] Monitor coverage with each PR (informational)
- [ ] Document coverage gaps in PHASE_4_ROADMAP.md

### Short-term (Phase 4)
- [ ] Add 25+ tests to case_pack.py (target 75%)
- [ ] Add 40+ tests to compliance_snapshot.py (target 80%)
- [ ] Enable --fail-under=50 in CI (hard gate)

### Medium-term (Phase 5+)
- [ ] Increase threshold to 60% (Phase 5), 70% (Phase 6)
- [ ] Weekly coverage trend tracking (optional)
- [ ] Code review: flag PRs that reduce coverage
