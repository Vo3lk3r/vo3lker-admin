# Phase 4 Week 1 — Coverage Sprint Backlog

**Branch**: `feat/phase4-wk1-coverage`
**Goal**: Expand coverage from 47.89% to 55%+
**Duration**: 1 week
**Focus**: Qualitative tests (targeted coverage), not blind coverage

---

## 📋 10 Tasks (Ready to Execute)

### Task 1: CasePack Path/Denylist Edgecases
**Module**: `src/case_pack.py` — `_resolve_user_path()`, `_is_denied()`
**Current Coverage**: 39.7%
**Target Tests**: 3-4 unit tests

**Edge Cases to Cover**:
```python
# Test 1: Absolute path (Windows + Unix style)
# Test 2: Relative path with .. navigation
# Test 3: Unicode path (ä, ö, ü, 中文, emoji)
# Test 4: Symlink traversal (security check)
```

**DoD**:
- [ ] Tests decov denylist (output/, backup/, .git, __pycache__)
- [ ] Tests cover safe path (within repo)
- [ ] Tests cover unicode path
- [ ] All tests pass

**Effort**: 1-2 hours
**File**: `tests/test_case_pack_paths.py`

---

### Task 2: CasePack Manifest/Hashes Invariants
**Module**: `src/case_pack.py` — `_write_manifest()`, `_compute_hashes()`
**Current Coverage**: 39.7%
**Target Tests**: 3-4 unit tests

**Invariants to Verify**:
```python
# Test 1: SHA256 hash consistency (same file = same hash)
# Test 2: Bytes field matches file size
# Test 3: created_at ISO format (YYYY-MM-DDTHH:MM:SS)
# Test 4: Manifest JSON is valid + readable
```

**DoD**:
- [ ] SHA256/bytes/created_at field consistency
- [ ] Manifest JSON valid (parseable)
- [ ] Hashes deterministic (reproducible)
- [ ] All tests pass

**Effort**: 1-2 hours
**File**: `tests/test_case_pack_manifests.py`

---

### Task 3: CasePack ErrorContext/ExitCode Mapping
**Module**: `src/case_pack.py` — error handling, exit codes
**Current Coverage**: 39.7%
**Target Tests**: 2-3 unit tests

**Exit Code Scenarios**:
```python
# Test 1: ConfigError -> exit 2 (missing config_path)
# Test 2: FileAccessError -> exit 7 (permission denied)
# Test 3: Unexpected exception -> exit 1 (wrapped)
# Test 4: Verify ErrorContext fields (file_path, operation, affected_data)
```

**DoD**:
- [ ] Expected failures map to correct exit codes
- [ ] ErrorContext captures metadata
- [ ] Exception chaining via `from e`
- [ ] All tests pass

**Effort**: 1-2 hours
**File**: `tests/test_case_pack_errors.py`

---

### Task 4: ComplianceSnapshot Date Parsing / Invalid Date
**Module**: `src/compliance_snapshot.py` — `_parse_date()`, `_date_range_inclusive()`
**Current Coverage**: 17.6% (very low)
**Target Tests**: 3-4 unit tests

**Date Scenarios**:
```python
# Test 1: Valid YYYY-MM-DD (2026-01-09)
# Test 2: Invalid format (01/09/2026, 09-Jan-2026)
# Test 3: Invalid date (2026-13-01, 2026-02-30)
# Test 4: Date range edge cases (from > to should raise)
# Test 5: Large date range (1000+ days) performance
```

**DoD**:
- [ ] Valid dates parse correctly
- [ ] Invalid dates raise ValueError with stable message
- [ ] Exception chaining: `raise ... from e`
- [ ] Date range validation (from <= to)
- [ ] All tests pass

**Effort**: 1-2 hours
**File**: `tests/test_compliance_snapshot_dates.py`

---

### Task 5: ComplianceSnapshot CopyOp Typing / Edgecases
**Module**: `src/compliance_snapshot.py` — `CopyOp`, `_copy_file()`
**Current Coverage**: 17.6%
**Target Tests**: 2-3 unit tests

**Typing Scenarios**:
```python
# Test 1: CopyOp dataclass (frozen, immutable)
# Test 2: Copy operation (src exists -> dest created)
# Test 3: Copy with nested dest_rel path (creates parents)
# Test 4: Copy with permission error (graceful handling)
```

**DoD**:
- [ ] mypy + runtime types consistent
- [ ] CopyOp frozen (immutable)
- [ ] Copy creates parent directories
- [ ] Permission errors handled gracefully
- [ ] All tests pass

**Effort**: 1 hour
**File**: `tests/test_compliance_snapshot_copy.py`

---

### Task 6: Inventory Sort Key Typing / Stable Ordering
**Module**: `src/case_pack.py` — `_write_inventory_csv()`, CSV ordering
**Current Coverage**: 39.7%
**Target Tests**: 2-3 unit tests

**Determinism Scenarios**:
```python
# Test 1: Inventory rows sorted by dest_rel (deterministic order)
# Test 2: CSV header matches fieldnames order (no surprises)
# Test 3: Special characters in dest_rel (unicode sorting)
# Test 4: Empty inventory (0 rows) handles gracefully
```

**DoD**:
- [ ] Inventory rows deterministically ordered (sorted(items, key=...))
- [ ] CSV header matches schema
- [ ] Unicode paths sorted consistently
- [ ] Empty case handled
- [ ] All tests pass

**Effort**: 1 hour
**File**: `tests/test_inventory_ordering.py`

---

### Task 7: Tracing Offline/Exporter Skip
**Module**: `src/tracing.py` — `setup_tracing()`, `get_tracer()`
**Current Coverage**: 89.7% (good, but edge cases)
**Target Tests**: 2-3 unit tests

**Tracing Scenarios**:
```python
# Test 1: OTLP endpoint unreachable -> graceful skip (no exception)
# Test 2: get_tracer() before setup_tracing() -> auto-init
# Test 3: Multiple get_tracer() calls -> same provider
# Test 4: Deterministic offline behavior (no network calls)
```

**DoD**:
- [ ] Tests run deterministically (no network)
- [ ] Offline tracing doesn't hang
- [ ] get_tracer() idempotent
- [ ] Exception handling silent (logs warning only)
- [ ] All tests pass

**Effort**: 1-2 hours
**File**: `tests/test_tracing_offline.py`

---

### Task 8: CI Coverage Gate (Soft Enforcement)
**Module**: CI/CD — pytest coverage reporting
**Current Coverage**: N/A (CI infrastructure task)
**Target**: Coverage artifact in CI

**CI Gate Task**:
```bash
# In .github/workflows/test.yml:
pytest --cov=src --cov-report=term-missing --cov-report=xml

# Artifact: coverage.xml (NOT committed, only CI artifact)
# Gate: Warn if < 50% (informational, non-blocking for now)
```

**DoD**:
- [ ] Coverage XML artifact uploaded (CI only)
- [ ] Coverage report accessible in GitHub Actions
- [ ] Coverage trend tracked (optional dashboard)
- [ ] No new artifacts in git diff

**Effort**: 0.5-1 hour
**File**: `.github/workflows/test.yml` (update)

---

### Task 9: Baseline Gate Hardening (Stage B.2 → B.3)
**Module**: Performance/Coverage baselines
**Current Coverage**: N/A (infrastructure task)
**Target**: Enforce determinism contract

**Baseline Hardening**:
```python
# Verify Stage B baselines are stable:
# 1. Coverage baseline: 47.89% (allow ±2% drift, warn if exceeded)
# 2. Test suite: ~15s (allow ±2s drift, warn if exceeded)
# 3. No artifact drift (eval_out*, coverage.xml)
```

**DoD**:
- [ ] Baseline measurements documented in CI logs
- [ ] Coverage drift < 2% (or alert)
- [ ] Performance drift < 2s (or alert)
- [ ] Determinism contract enforced (idempotent runs)

**Effort**: 0.5-1 hour
**File**: CI workflow updates + baseline monitoring

---

### Task 10: Documentation Update (README/STATUS_DASHBOARD)
**Module**: User documentation
**Current Coverage**: N/A (docs task)
**Target**: Update KPIs and commands

**Doc Updates**:
```markdown
# Update sections in README.md + STATUS_DASHBOARD.md:
- Current coverage: 47.89% -> [NEW WEEK 1 VALUE]%
- Command: pytest --cov (ensure latest)
- Week 1 Progress: 0% -> [COMPLETION]%
```

**DoD**:
- [ ] README.md coverage KPI updated
- [ ] STATUS_DASHBOARD.md progress bar updated
- [ ] PHASE_4_EXECUTION_PLAN.md Week 1 marked complete
- [ ] No other changes in docs

**Effort**: 0.5 hour
**File**: `README.md`, `STATUS_DASHBOARD.md`, `PHASE_4_EXECUTION_PLAN.md`

---

## 📊 Expected Coverage Progression

| Task | Module | Start | Target | Est. Gain |
|------|--------|-------|--------|-----------|
| 1-3 | case_pack.py | 39.7% | 55%+ | +15% |
| 4-6 | compliance_snapshot.py | 17.6% | 40%+ | +20% |
| 7 | tracing.py | 89.7% | 95%+ | +5% |
| **Overall** | **src/** | **47.89%** | **55%+** | **+7%** |

---

## ✅ Execution Order (Sequential)

1. **Hours 1-3**: Task 1, 2, 3 (CasePack focus)
2. **Hours 4-6**: Task 4, 5, 6 (ComplianceSnapshot focus)
3. **Hours 7-8**: Task 7 (Tracing edge cases)
4. **Hours 8-9**: Task 8, 9 (CI infrastructure)
5. **Hour 9**: Task 10 (Docs sync)

---

## 🎯 Success Criteria (End of Week 1)

- [ ] All 10 tasks completed
- [ ] coverage: 47.89% → 55%+ ✅
- [ ] pytest: 132 → 150+ tests passing
- [ ] All tests green (no flaky tests)
- [ ] PR ready for review (feat/phase4-wk1-coverage)

---

## 📈 Measurement

**Before Week 1**:
```bash
pytest -q --cov=src --cov-report=term-missing --basetemp .pytest_tmp
# 47.89% (132 tests)
```

**After Week 1** (target):
```bash
pytest -q --cov=src --cov-report=term-missing --basetemp .pytest_tmp
# 55%+ (150+ tests)
```

---

## 🔗 References

- **Coverage by module**: COVERAGE_THRESHOLDS.md (per-module breakdown)
- **Phase 4 full plan**: PHASE_4_ROADMAP.md
- **Error framework**: ERROR_HANDLING.md
- **Test patterns**: tests/ (existing test examples)

---

**Status**: 📋 **Ready to Execute**
**Branch**: `feat/phase4-wk1-coverage`
**Estimated Duration**: 1 week (9 hours, ~1-2 hours per day)
