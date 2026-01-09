# CI Guardrails & Best Practices

## Purpose

This document defines the standards and constraints for maintaining stable, reproducible CI/CD pipeline execution and test reliability.

---

## Coverage Thresholds & Buffer Management

### Current Configuration

- **Coverage Threshold** (fail_under): **70%** (pytest.ini)
- **Target Real Coverage**: **≥72%** (provides +2pp safety buffer)
- **Current Measured Coverage**: **71.15%** ✅

### Buffer Rationale

The buffer is created by maintaining **real coverage above the threshold**, not by raising the threshold itself:
- Threshold stays at 70% (easier to reason about, stable gate)
- Real coverage naturally rises through test additions
- 71-72% headroom prevents flaky CI on borderline coverage

### When Coverage Drops Below 72%

1. **Immediate Action**: Review merged PRs for coverage regressions
2. **Medium-term**: Add 1-2 integration tests to key hotspots (focus on high-hit-count paths)
3. **Never**: Raise threshold (fail_under) without buffer
4. **Never**: Lower threshold unless intentional strategic change

---

## Test Isolation & Determinism Contract

### Mandatory Practices

#### 1. **Temporary Directories (pytest tmp_path)**
- **Requirement**: All file I/O must use `tmp_path` fixture (provided by pytest)
- **Why**: Avoids pollution, ensures test parallelization safety
- **Pattern**:
  ```python
  def test_example(tmp_path: Path):
      out_dir = tmp_path / "output"
      out_dir.mkdir()
      # ... test code ...
  ```

#### 2. **No External Calls**
- **Forbidden**:
  - Network calls (HTTP, DNS, registry)
  - External service calls (AWS, Azure, GitHub API during test execution)
  - Subprocess calls to external tools
  - File system access outside `tmp_path` or repo root

- **Exception**: Build-time imports and setup code can validate environment (e.g., detecting Python version)

#### 3. **Determinism Contract**
- **All tests must be reproducible**: Same inputs → same outputs
- **Timestamps/mtimes**: Only compare if explicitly fixed via `os.utime()` or frozen in test
- **Random seeds**: Set `random.seed()` or `np.random.seed()` if randomness is used
- **No time-based assertions**: Avoid assertions on `time.time()`, only use for benchmark comparisons

### Pytest Configuration
```ini
[pytest]
addopts =
    --basetemp .pytest_tmp
    -v
    --strict-markers
```

- `--basetemp .pytest_tmp`: All temporary files go to `.pytest_tmp/` (gitignored, safe for cleanup)

---

## Test Execution Standards

### Running Tests Locally

```bash
# Quick smoke test (fast, high-value tests)
pytest tests/test_ci_hardening_buffer.py -v

# Full test suite with coverage
pytest tests/ --cov=src --cov-report=term-missing --basetemp .pytest_tmp

# Check threshold
coverage report --fail-under=70 --include='src/*'
```

### CI Execution (GitHub Actions)

- Tests run on **Windows latest** (python 3.11 + 3.12 matrix)
- Coverage aggregated across matrix runs
- Threshold enforced via `coverage report --fail-under=70`

---

## Flakiness Mitigation

### Known Flaky Scenarios (Avoid)

| Scenario | Risk | Mitigation |
|----------|------|-----------|
| File timestamp comparisons | Platform-dependent (NTFS) | Fix mtimes explicitly with `os.utime()` |
| Process temp dirs cleanup | Permission issues on Windows | Use `--basetemp .pytest_tmp` (always) |
| Pytest symlink resolution | Windows UAC + pytest symlink setup | Use absolute paths in assertions |
| External API mocking | Mock responses optional, leads to drift | Mock all external calls (unittest.mock) |

### Retry Policy

- **Default**: No retries (tests should be deterministic)
- **Exception**: Flaky infrastructure-dependent tests (marked `@pytest.mark.flaky(reruns=2)`)
- **Max retries**: 2 (exceeding this signals deeper issue)

---

## Coverage Gap Management

### High-Value Targets for Future Tests

Ordered by ROI (lines of code hit per test added):

1. **legal_render.py** (~85% hit rate potential)
   - Template rendering paths
   - PDF generation error cases
   - Manifest writing logic

2. **automation.py + case_pack.py** (~70-75% hit rate potential)
   - Integration tests for full workflows
   - Error paths (missing files, permission errors)
   - Manifest round-trip validation

3. **compliance_snapshot.py** (~60% hit rate potential)
   - Multi-date snapshot aggregation
   - SSOT register snapshots
   - Evidence manifest copying

---

## Pre-Commit & Linting

### Automated Checks (pre-commit)

- **ruff**: Import ordering, E402 suppression (with `# noqa: E402` in sys.path setup blocks)
- **ruff-format**: Code formatting (auto-fixed)
- **check-yaml**: YAML syntax
- **trim-trailing-whitespace**: File hygiene

### Manual Local Validation

```bash
# Format code
ruff format src/ tests/

# Check for issues
ruff check src/ tests/ --fix

# Verify before push
git diff HEAD
```

---

## PR Merge Policy

### Definition of Done

- ✅ All tests passing (246+ tests, >= 71% coverage)
- ✅ No regressions in coverage (commit-to-commit)
- ✅ Pre-commit hooks pass
- ✅ Code review approved
- ✅ No unknown external dependencies introduced

### Merge Strategy

- **Default**: Squash merges (clean history, easy revert)
- **Exception**: Large features may use regular merges (keep granular history)

---

## Emergency Response

### If CI Fails Unexpectedly

1. **Check local reproducibility**:
   ```bash
   pytest tests/ --cov=src --basetemp .pytest_tmp
   ```

2. **If local passes, CI fails** (transient issue):
   - Retry GitHub Actions run
   - Check for file system stale state (Windows temp cleanup)

3. **If both fail**:
   - Identify test name from error
   - Run single test with `pytest tests/test_name.py -vv --tb=long`
   - Check for external dependency or environment issue

---

## Maintenance Schedule

| Task | Frequency | Owner |
|------|-----------|-------|
| Coverage measurement | Per commit | CI (automated) |
| Threshold review | Monthly | Team |
| Flaky test audit | Bi-weekly | Team |
| Dependency updates | Monthly | Team |

---

## References

- **Coverage threshold**: pytest.ini `[coverage:report] fail_under = 70`
- **Test temp dir**: `.pytest_tmp/` (gitignored)
- **Latest run**: `pytest tests/ -q --cov=src --basetemp .pytest_tmp`

**Last Updated**: January 9, 2026
**Owner**: CI/CD Team
