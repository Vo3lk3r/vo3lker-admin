# Phase 4 Execution Plan

**Version**: 1.0
**Status**: Ready for Sprint Planning
**Last Updated**: January 9, 2026

---

## 🎯 Immediate Action Items

### Priority 1: Merge PR #20 (Hygiene)
**Branch**: `feat/stage-b0-hygiene`
**PR**: #20
**Status**: Ready for merge (all checks passing)

```bash
# After approval:
git switch feat/stage-b0-hygiene
git log --oneline -1
# Then merge via GitHub UI or:
git switch main && git merge feat/stage-b0-hygiene
git push
```

**Expected Impact**: Clean main branch, artifact tracking removed

---

### Priority 2: Fix urllib3 CVE (New PR)
**Finding**: CVE-2026-21441 (urllib3 2.6.2)
**Fix**: Upgrade to 2.6.3+
**Effort**: <5 mins

```bash
# Create new branch
git switch -c fix/cve-urllib3-2026-21441

# Edit requirements.txt
# Change: urllib3==2.6.2
# To:     urllib3>=2.6.3

# Test
pip install -r requirements.txt
pip-audit  # Should show no CVEs

# Commit & push
git add requirements.txt
git commit -m "fix: upgrade urllib3 to 2.6.3 (CVE-2026-21441)"
git push -u origin fix/cve-urllib3-2026-21441
```

**Expected Impact**: Zero security CVEs, pip-audit clean

---

## 📋 Phase 4 Week-by-Week Plan

### Week 1: Coverage Foundation (Track A)

**Goal**: case_pack.py + compliance_snapshot.py coverage tests
**Target**: +30% combined coverage

#### Task A.1: case_pack.py Tests (39.7% → 75%)
**Module**: `src/case_pack.py` (687 statements)
**Current Gap**: ~40% statements uncovered
**Estimated Tests**: 15-20 new unit tests

```python
# Focus areas (low coverage):
- _resolve_user_path() — path resolution logic
- _write_inventory_csv() — CSV generation
- _parse_attachments_from_response_manifest() — manifest parsing
- _maybe_write_pdf_cover() — optional PDF generation
- build_legal_case_pack_v2() — main entry point (complex logic)
```

**Effort**: 2-3 days
**Deliverable**: `tests/test_case_pack_expanded.py` (~500-700 lines)

#### Task A.2: compliance_snapshot.py Tests (17.6% → 80%)
**Module**: `src/compliance_snapshot.py` (460 statements)
**Current Gap**: ~80% statements uncovered
**Estimated Tests**: 15-20 new unit tests

```python
# Focus areas (very low coverage):
- _date_range_inclusive() — date math
- _load_ssot_changes_from_digest_manifest() — manifest loading
- build_parser() — argument parsing
- main() — orchestration logic (complex multi-step process)
- _parse_digest_message_and_artifact_counts() — digest parsing
```

**Effort**: 3-4 days
**Deliverable**: `tests/test_compliance_snapshot_expanded.py` (~600-800 lines)

#### Expected Outcome
- coverage: 47.89% → 55-60%
- Ready for Phase 4 Week 2 (automation.py + errors.py)

---

### Week 2: Additional Coverage (Track A Continuation)

**Goal**: Reach 65% coverage threshold

#### Task A.3: automation.py Tests (61.5% → 85%)
**Effort**: 1-2 days
**Target**: +10% (40 statements)

#### Task A.4: errors.py Tests (56% → 80%)
**Effort**: 1-2 days
**Target**: +10% (30 statements)

#### Expected Outcome
- coverage: 60% → 65%+ ✅ Phase 4 target achieved

---

### Week 3: CI Hardening (Track B)

**Goal**: Enforce coverage in CI, integrate security scanning

#### Task B.1: Coverage Enforcement
**What**: Add `--fail-under=50` to pytest in CI
**Where**: `.github/workflows/test.yml` (or `verify` command)
**Effort**: <1 day

```yaml
# Before
pytest --cov=src --cov-report=html

# After
pytest --cov=src --cov-report=html --fail-under=50
```

#### Task B.2: Security Scanning in CI
**What**: Integrate pip-audit + bandit in workflow
**Where**: New job in `.github/workflows/security.yml`
**Effort**: 1 day

```yaml
- name: Pip audit
  run: pip-audit

- name: Bandit
  run: bandit -r src -f json -o bandit-report.json
```

#### Task B.3: Dependency Caching (Optional)
**Effort**: <1 day (optional for Phase 5+)

#### Expected Outcome
- CI enforces 50% coverage minimum
- Security scanning integrated
- Ready for Phase 4 Week 4 (evaluation + docs)

---

### Week 4: Evaluation & Documentation (Track C + D)

**Goal**: Verify semantic evaluator, complete Phase 4 docs

#### Task C.1: Semantic Evaluator Verification
**What**: Ensure Claude Sonnet 4 integration works end-to-end
**Where**: `eval/evaluators/semantic_quality.py`
**Effort**: 1-2 days (mostly testing)

#### Task D.1-D.3: Documentation Sprint
**Deliverables**:
- D.1: DETERMINISM.md (parallel execution guarantees)
- D.2: Architecture diagrams (Mermaid)
- D.3: Troubleshooting guide

**Effort**: 2-3 days
**Target**: 3 complete docs

#### Expected Outcome
- Semantic evaluator verified + documented
- Architecture documented (Mermaid diagrams)
- Troubleshooting guide for common issues

---

## 📊 Success Criteria

### Coverage
- [ ] Case_pack.py: 75%+ (currently 39.7%)
- [ ] Compliance_snapshot.py: 80%+ (currently 17.6%)
- [ ] Overall: 65%+ (currently 47.89%)

### CI
- [ ] `--fail-under=50` enforcement active
- [ ] Security scanning (pip-audit + bandit) integrated
- [ ] All CI workflows green

### Evaluation
- [ ] Semantic evaluator verified (AWS OpenAI + fallback)
- [ ] 50 test scenarios passing
- [ ] Pass-rate >= 70% (nice-to-have)

### Documentation
- [ ] DETERMINISM.md complete
- [ ] Architecture diagrams created
- [ ] Troubleshooting guide complete

---

## 🔄 Parallel Work (Optional)

**While waiting for reviews/approvals**:

1. Prepare test cases for A.1 (case_pack.py)
   - Write test outlines (without implementation)
   - Identify edge cases
   - Estimated: 2-3 hours

2. Research compliance_snapshot.py edge cases
   - Date range logic
   - Manifest parsing variations
   - Estimated: 2-3 hours

3. Prepare security scanning CI integration
   - Create bandit + pip-audit job stubs
   - Test locally
   - Estimated: 2-3 hours

---

## 📈 Metrics to Track

| Week | Metric | Target | Current |
|------|--------|--------|---------|
| 1 | Coverage | 55-60% | 47.89% |
| 2 | Coverage | 65%+ | 55-60% |
| 3 | CI Pass | 100% | 100% |
| 4 | Eval Pass-Rate | 70%+ | 46.4% |

---

## 🚀 Go/No-Go Decision Points

### Pre-Week 1
- [ ] PR #20 merged
- [ ] urllib3 CVE PR merged
- [ ] All main branch tests passing (132/132)

### Post-Week 1
- [ ] Coverage: 55%+ (or >90% of target achieved)
- [ ] Tests added: case_pack (10+ tests)
- [ ] Decision: Proceed to Week 2? (YES unless <50% progress)

### Post-Week 2
- [ ] Coverage: 65%+ ✅
- [ ] Tests added: compliance_snapshot (10+ tests)
- [ ] Decision: Proceed to Week 3? (YES)

### Post-Week 3
- [ ] CI: Coverage enforcement active
- [ ] CI: Security scanning integrated
- [ ] Decision: Proceed to Week 4 docs? (YES)

### End of Phase 4
- [ ] Coverage: 65%+ ✅
- [ ] CI: Hardened ✅
- [ ] Evaluation: Verified ✅
- [ ] Docs: 3 new guides complete ✅
- **Go-Live**: Phase 4 Complete → Phase 5 Planning

---

## 📞 Questions?

See these documents:
- **Coverage Details**: COVERAGE_THRESHOLDS.md
- **Phase 4 Full Roadmap**: PHASE_4_ROADMAP.md
- **Security Findings**: SECURITY_BASELINE.md
- **Performance Metrics**: PERFORMANCE_BASELINE.md

---

**Ready to start Week 1?** (y/n)
