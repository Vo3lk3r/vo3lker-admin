# Security Baseline — Stage B.1

**Date**: 2026-01-09
**Tools**: pip-audit, bandit
**Status**: ✅ BASELINE ESTABLISHED

---

## Dependency Vulnerabilities

### pip-audit Results

| Package | Version | CVE | Severity | Fix | Status |
|---------|---------|-----|----------|-----|--------|
| urllib3 | 2.6.2 | CVE-2026-21441 | **Medium** | 2.6.3+ | 🔴 OPEN |

### Remediation (Priority: HIGH)

**Issue**: CVE-2026-21441 in urllib3 2.6.2
```bash
pip install --upgrade urllib3>=2.6.3
# Then update requirements.txt:
urllib3>=2.6.3
```

**Impact**: Affects OpenAI API calls (via urllib3 → requests chain)
**Timeline**: Apply immediately (affects production evaluation runs)

---

## Static Code Analysis

### bandit Results

**Total Issues**: 9 (all LOW severity)

#### Category Breakdown

| Issue ID | Type | Count | Severity | Confidence | Assessment |
|----------|------|-------|----------|-----------|------------|
| B603 | subprocess without shell_equals_true | 2 | Low | High | ✅ Expected (git CLI) |
| B607 | start_process_with_partial_path | 2 | Low | High | ✅ Expected (git CLI) |
| B110 | try_except_pass | 4 | Low | High | ⚠️ Acceptable (graceful degradation) |
| B112 | try_except_continue | 1 | Low | High | ⚠️ Acceptable (loop recovery) |

#### Detailed Findings

##### B603/B607 — Subprocess Git Calls (src/case_pack.py)
**Location**: Lines 1003, 1009
**Code**:
```python
branch = subprocess.check_output(
    ["git", "-C", str(root), "rev-parse", "--abbrev-ref", "HEAD"], text=True
).strip()
```

**Assessment**: ✅ **ACCEPTABLE**
- Uses subprocess.check_output with explicit argument list (no shell injection risk)
- Git is trusted, immutable system command
- Used only in internal utilities (not user-facing)
- Recommendation: Add `#nosec B603,B607` if needed to suppress warnings

##### B110/B112 — Exception Handling (Multiple Files)
**Locations**:
- src/case_pack.py:1186 (try_except_pass)
- src/compliance_snapshot.py:308 (try_except_continue)
- src/evidence.py:62 (try_except_pass)
- src/meta_governor_runner.py:177 (try_except_pass)
- src/tracing_integration_examples.py:52 (try_except_pass)

**Assessment**: ⚠️ **ACCEPTABLE (Graceful Degradation)**
- All exceptions are intentionally caught for robustness
- Comments explain intent (e.g., "Fall through to uncached")
- These are defensive patterns in automation tooling
- Recommendation: Keep as-is; these patterns enable resilient operations

---

## Coverage & Remediation Plan

### Immediate Actions (CRITICAL)

1. **Upgrade urllib3** (CVE-2026-21441)
   ```bash
   pip install --upgrade urllib3>=2.6.3
   pip freeze > requirements.txt
   ```
   **Verification**:
   ```bash
   pip-audit  # Should show 0 vulnerabilities
   ```

### Future Actions (OPTIONAL)

2. **Code Style**: Address LOW-severity bandit warnings
   - Option A: Add `#nosec` pragmas (suppress)
   - Option B: Refactor try-except patterns (long-term)
   - Current state is acceptable for Stage B

3. **Dependency Audit**: Monthly `pip-audit` in CI
   - Add to GitHub Actions verify.yml
   - Fail on HIGH/CRITICAL, warn on MEDIUM

---

## Acceptance Criteria (Stage B.1)

- ✅ pip-audit baseline run completed
- ✅ bandit baseline run completed
- ✅ Findings documented with severity + remediation
- ✅ High-priority CVE identified (urllib3 → fix in next PR)
- ✅ Low-severity code warnings categorized (acceptable for now)

---

## Next Steps (Stage B.2+)

- [ ] Fix urllib3 CVE in dedicated PR
- [ ] Add `pip-audit` to CI (verify.yml)
- [ ] Add `bandit` to pre-commit hooks (optional)
- [ ] Quarterly security audit reviews
