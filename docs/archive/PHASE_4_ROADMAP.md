# Phase 4 Roadmap — Advanced Features & Hardening

**Timeline**: February 2026 (4-6 weeks)
**Phase 3 Status**: ✅ COMPLETE (Batch1 + CI Hardening)
**Stage B.0 Status**: ✅ READY FOR MERGE (PR #20 pending)

---

## 🎯 Phase 4 Goals

### Primary Objectives
1. **Expand Test Coverage** (47.89% → 65%)
   - Focus: case_pack.py, compliance_snapshot.py, automation.py, errors.py
   - Effort: ~30-40 test cases
   - Timeline: Week 1-2

2. **Harden CI/CD Pipeline** (99% → 100% pass)
   - Enforce coverage threshold (--fail-under=50)
   - Add integrated security scanning (pip-audit + bandit in verify.yml)
   - Enable dependency caching in GitHub Actions
   - Timeline: Week 2

3. **Advanced Evaluation Features**
   - Semantic Quality (Claude Sonnet 4) integration verification
   - Evaluation trend tracking (optional, low priority)
   - Timeline: Week 3

4. **Documentation & Knowledge Transfer**
   - DETERMINISM.md: comprehensive guide (CI hook + local repro)
   - Architecture diagrams (Agent interactions, data flow)
   - Troubleshooting guide (common errors + fixes)
   - Timeline: Week 3-4

### Secondary Objectives
- Performance profiling (identify slow queries, optimize)
- Optional: Nightly evaluation runs (CI artifact trending)
- Optional: Multi-container deployment (stretch goal)

---

## 📋 Detailed Tasks

### TRACK A: Test Coverage Expansion

#### A.1 — case_pack.py Coverage (39.7% → 75%)
**Effort**: 10-15 test cases
**Priority**: HIGH
**Ticket**: TBD

**Missing Coverage Areas**:
```
- Zip creation + deterministic ordering
- Manifest generation (JSON + SHA256)
- Evidence file selection + copying
- Legal letter rendering
- Artifact inventory building
```

**Test Template**:
```python
def test_build_case_pack_integration():
    """Full end-to-end case pack generation."""
    # Setup: Create registry, artifacts
    # Execute: build_case_pack(case_id="TEST_001", ...)
    # Assert: ZIP exists, manifest valid, hashes correct
```

#### A.2 — compliance_snapshot.py Coverage (17.6% → 80%)
**Effort**: 15-20 test cases
**Priority**: HIGH
**Ticket**: TBD

**Missing Coverage Areas**:
```
- Date range filtering (inclusive boundary tests)
- Digest parsing + artifact extraction
- SSOT snapshot copying (registers + schemas)
- ZIP creation + deterministic ordering
- Registry change summary aggregation
```

#### A.3 — automation.py Coverage (61.5% → 85%)
**Effort**: 5-10 test cases
**Priority**: MEDIUM
**Ticket**: TBD

**Missing Coverage Areas**:
```
- CLI argument parsing edge cases
- File I/O error handling (permission denied, not found)
- Report generation + manifest creation
```

#### A.4 — errors.py Coverage (56% → 80%)
**Effort**: 5-8 test cases
**Priority**: MEDIUM
**Ticket**: TBD

**Missing Coverage Areas**:
```
- All exception classes (wrap_exception, context serialization)
- Exit code mapping (0-8)
- ErrorContext construction + field validation
```

**Acceptance Criteria (Track A)**:
- ✅ All test cases written + passing
- ✅ Coverage reported >= 65% (overall)
- ✅ case_pack.py >= 75%, compliance_snapshot.py >= 80%
- ✅ CI --fail-under=50 enforced

---

### TRACK B: CI/CD Hardening

#### B.1 — Coverage Enforcement
**Effort**: 1 PR (~1 hour)
**Priority**: HIGH
**Status**: Ready to implement

**Changes**:
```yaml
# .github/workflows/verify.yml
- name: Coverage Check
  run: |
    pytest -q --cov=src --cov-report=term-missing --cov-report=xml --basetemp .pytest_tmp
    python -m coverage report --fail-under=50 --precision=2  # Fail if < 50%
```

**Threshold Roadmap**:
- Phase 4: 50%
- Phase 5: 60%
- Phase 6: 70%

#### B.2 — Security Scanning Integration
**Effort**: 1 PR (~2 hours)
**Priority**: HIGH
**Status**: Ready to implement

**Changes**:
```yaml
# .github/workflows/verify.yml
- name: Security Audit
  run: |
    pip-audit  # Fail on HIGH/CRITICAL CVEs
    bandit -r src --fail-under=8  # Fail if > 8 issues (current: 9, already below)
```

**Known Findings** (from Stage B.1):
- urllib3 2.6.2 → CVE-2026-21441 (fix: upgrade to 2.6.3)
- 9 LOW-severity bandit warnings (acceptable for DevOps tooling)

#### B.3 — Dependency Caching
**Effort**: 1 PR (~30 min)
**Priority**: LOW
**Status**: Optional

**Expected Benefit**: 30-40% faster CI (skip pip install for unchanged deps)

```yaml
- uses: actions/setup-python@v5
  with:
    python-version: '3.12'
    cache: 'pip'
```

**Acceptance Criteria (Track B)**:
- ✅ Coverage enforcement active (--fail-under=50)
- ✅ Security scanning integrated (pip-audit + bandit in verify.yml)
- ✅ No unaddressed HIGH/CRITICAL CVEs
- ✅ CI passes 100% (all checks green)

---

### TRACK C: Advanced Evaluation

#### C.1 — Semantic Evaluator Verification
**Effort**: 3-5 hours
**Priority**: MEDIUM
**Status**: Research phase (already partially done in Phase 3)

**Checklist**:
- [ ] Verify Azure OpenAI credentials setup (AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY)
- [ ] Test Claude Sonnet 4 model integration
- [ ] Verify fallback heuristics (no-Azure scenario)
- [ ] Document Azure setup in SECURITY_BASELINE.md
- [ ] Add to verify.yml (optional: full evaluation in nightly run)

#### C.2 — Evaluation Trend Tracking (OPTIONAL)
**Effort**: 8-12 hours
**Priority**: LOW (stretch goal)
**Status**: Deferred to Phase 5

**Goal**: Track evaluation metrics weekly, identify regressions

**Implementation**:
```python
# eval/trend_tracker.py (new)
# Parse evaluation_summary.json
# Compare against weekly baseline
# Alert if pass-rate drops > 5%
```

**Acceptance Criteria (Track C)**:
- ✅ Semantic evaluator working with/without Azure
- ✅ Fallback heuristics verified
- ✅ Documentation updated

---

### TRACK D: Documentation & Knowledge Transfer

#### D.1 — DETERMINISM.md
**Effort**: 2-3 hours
**Priority**: HIGH
**Status**: Outline ready (from Phase 2)

**Sections**:
1. Determinism Definition (reproducibility, ordering, timestamps)
2. CI Hook (pre-commit, GitHub Actions reproducibility)
3. Local Reproduction (step-by-step commands)
4. Testing Strategy (4 regression tests, edge cases)
5. Known Non-Determinisms (Python internals, filesystem ordering)
6. Troubleshooting (what to do if tests fail non-deterministically)

#### D.2 — Architecture Diagrams
**Effort**: 3-4 hours
**Priority**: MEDIUM
**Status**: Text-based (use Mermaid diagrams)

**Diagrams to Create**:
1. Agent interactions (AGENTS.md expansion)
2. Data flow (input → processing → output)
3. CI pipeline (9 steps of verify)
4. Evaluation architecture (4 evaluators + runner)

#### D.3 — Troubleshooting Guide
**Effort**: 2 hours
**Priority**: MEDIUM
**Status**: Collect common issues

**Common Issues** (to document):
- Pre-commit linting failures (E402, SIM117, etc.)
- Azure OpenAI credential errors
- Coverage threshold not met
- Git conflicts in multi-branch workflows

#### D.4 — README Addendum (DONE in Stage B.4)
**Effort**: 1 hour
**Priority**: HIGH
**Status**: ✅ COMPLETE

**Added Sections**:
- Running CI locally (pytest, pre-commit, security, baseline)
- CI artifacts & baselines (coverage, security, performance)

**Acceptance Criteria (Track D)**:
- ✅ DETERMINISM.md complete (500+ words)
- ✅ Architecture diagrams in place (Mermaid)
- ✅ Troubleshooting guide (10+ common issues)
- ✅ README updated (CI local, baselines)

---

## 📊 Metrics & KPIs

### Coverage
| Metric | Current | Phase 4 | Phase 6 |
|--------|---------|---------|---------|
| Overall | 47.89% | 65% | 75%+ |
| case_pack.py | 39.7% | 75% | 85%+ |
| compliance_snapshot.py | 17.6% | 80% | 85%+ |

### Test Suite
| Metric | Current | Phase 4 | Target |
|--------|---------|---------|--------|
| Tests | 132 | 155+ | 200+ |
| Pass Rate | 100% | 100% | 100% |
| Execution Time | ~15s | ~20s | <30s |

### Security
| Metric | Current | Phase 4 | Target |
|--------|---------|---------|--------|
| HIGH/CRITICAL CVEs | 0 | 0 | 0 |
| Bandit Issues | 9 (LOW) | <10 | <5 |

### Documentation
| Artifact | Status | Phase 4 |
|----------|--------|---------|
| EVALUATORS.md | ✅ Complete | Keep current |
| DETERMINISM.md | ⚠️ Outline | ✅ Complete |
| SECURITY_BASELINE.md | ✅ Complete (Stage B.1) | Update quarterly |
| PERFORMANCE_BASELINE.md | ✅ Complete (Stage B.2) | Update monthly |
| COVERAGE_THRESHOLDS.md | ✅ Complete (Stage B.3) | Update monthly |
| Architecture Diagrams | ❌ Missing | ✅ Add Mermaid |
| Troubleshooting Guide | ❌ Missing | ✅ Create |

---

## 🗓️ Timeline & Milestones

### Week 1: Coverage Testing
- Mon-Tue: Implement A.1 (case_pack.py tests)
- Wed-Thu: Implement A.2 (compliance_snapshot.py tests)
- Fri: Code review + merge

**Deliverable**: A.1 + A.2 PRs merged, coverage >55%

### Week 2: Coverage + CI Hardening
- Mon-Tue: Implement A.3 + A.4 (automation + errors)
- Wed: B.1 + B.2 (coverage + security CI integration)
- Thu-Fri: Testing + merge

**Deliverable**: All Track A + B PRs merged, coverage >= 65%, CI hardened

### Week 3: Evaluation + Documentation
- Mon-Tue: C.1 (semantic evaluator verification)
- Wed-Fri: D.1 + D.2 + D.3 (DETERMINISM, diagrams, troubleshooting)

**Deliverable**: Evaluation verified, 3 major docs complete

### Week 4: Review & Stabilization
- Fri: Code review, bug fixes
- Final: Phase 4 Release (tag v4.0.0)

**Deliverable**: Phase 4 complete, all KPIs met

---

## 🚫 Out of Scope (Phase 5+)

- C.2: Evaluation trend tracking (deferred to Phase 5)
- B.3: Dependency caching (optional, low priority)
- Performance profiling (deferred to Phase 5)
- Multi-container deployment (stretch goal for Phase 6)

---

## 📝 Success Criteria

**Phase 4 is DONE when**:
- ✅ Coverage >= 65% (Track A complete)
- ✅ CI enforcement active (--fail-under=50) + all checks green (Track B complete)
- ✅ Semantic evaluator verified + documented (Track C)
- ✅ DETERMINISM.md, Architecture, Troubleshooting complete (Track D)
- ✅ All PRs merged to main
- ✅ Release notes published (v4.0.0)

---

## 📌 References

- Phase 3 Completion: [FINAL_IMPLEMENTATION_REPORT.md](FINAL_IMPLEMENTATION_REPORT.md)
- Evaluation Framework: [docs/EVALUATORS.md](../EVALUATORS.md)
- Agent Architecture: [AGENTS.md](../../AGENTS.md)
- Coverage Details: [COVERAGE_THRESHOLDS.md](../COVERAGE_THRESHOLDS.md)
- Security Details: [SECURITY_BASELINE.md](../SECURITY_BASELINE.md)

