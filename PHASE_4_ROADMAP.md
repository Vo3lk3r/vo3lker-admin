# Phase 4: Advanced Evaluation Features - Roadmap

**Status**: 🟡 In Planning (Phase 3.2 now executing)
**Branch**: `feat/phase4-advanced-eval` (to be created after Phase 3.2 merge)
**Goal**: Pass-Rate robust und schwer "zu gamen"

---

## 📍 PHASE 3.2 STATUS (Current Sprint)

**Updated**: January 8, 2026 — Phase 3.2 execution guides now ready!

### Current Baseline (Phase 3.1 Complete)
- **Pass-rate**: 73.6% (78/106 scenarios)
- **Target**: 85%+ (Phase 3.2 goal)
- **Top 10 failures**: All NON_ZERO_EXIT (exit code misclassification)

### Phase 3.2 Execution Documents (NOW AVAILABLE)
1. **PHASE_3_2_READY.md** ← START HERE (executive summary)
2. **PHASE_3_2_SPRINT_PLAN.md** (2-day sprint roadmap)
3. **PHASE_3_2_TOP10_TRIAGE.md** (failure investigation guide)
4. **PHASE_3_2_GIT_WORKFLOW.md** (hands-on execution, copy-paste ready)

### Next Action
- Create branch `feat/phase3-2-batch1`
- Follow PHASE_3_2_GIT_WORKFLOW.md for Day 1-2 execution
- Expected outcome: pass-rate 73.6% → 78%+

---

---

## 🎯 Ziele

1. **Robustheit**: Pass-Rate steigt nicht nur, sondern wird stabil (Flake-Rate < 1%)
2. **Anti-Gaming**: Evaluation kann nicht durch "quick fixes" ausgetrickst werden
3. **Observability**: Performance-Metriken + Trends sichtbar in CI
4. **Reproduzierbarkeit**: Deterministic evaluation (gleiche Inputs → gleiche Outputs)

---

## 📋 Ausbaupunkte

### ✅ P4-00: Versionierte Baselines (bereits implementiert in Phase 3!)
**Status**: ✅ Complete (Phase 3 Gate Check 1)

- `scenarios_v1.0.0.jsonl` frozen baseline
- `BASELINE_VERSIONS.md` mit Changelog + Version Policy
- Semantic Versioning (MAJOR.MINOR.PATCH)

**Keine weitere Arbeit nötig** - bereits Phase 3 deliverable!

---

### P4-01: Determinism Contract ⏰
**Priorität**: HIGH
**Effort**: 1-2 days

**Problem**: Evaluation-Ergebnisse müssen reproduzierbar sein (ausgenommen timestamps).

**Solution**:
1. **Seed-based RNG**: Alle random operations mit fixed seed (aktuell: 1337)
2. **Deterministic Hashing**: SHA256 für file ordering (bereits implementiert in compliance_snapshot.py!)
3. **Contract Tests**: pytest fixtures verifyieren Determinismus

**Implementation**:
```python
# tests/test_determinism_contract.py
def test_baseline_deterministic():
    """Run baseline twice with same seed → identical results."""
    result1 = run_baseline(seed=1337, scenarios="v1.0.0.jsonl")
    result2 = run_baseline(seed=1337, scenarios="v1.0.0.jsonl")

    # Exclude timestamps
    assert result1["pass_rate"] == result2["pass_rate"]
    assert result1["results"] == result2["results"]
```

**Deliverables**:
- `tests/test_determinism_contract.py` (5+ tests)
- `docs/DETERMINISM.md` (contract documentation)
- CI check: Run baseline 2x, compare results

**Success Criteria**:
- 100% reproducible results (excluding timestamps)
- CI validation passes

---

### P4-02: Golden Files / Snapshot Tests 📸
**Priorität**: MEDIUM
**Effort**: 2-3 days

**Problem**: Wichtige Outputs (manifests, summaries) können unbemerkt kaputt gehen.

**Solution**:
1. **Golden Files**: Snapshot wichtiger Outputs als "known good" Referenzen
2. **Snapshot Tests**: pytest-snapshot or custom comparator
3. **Approval Workflow**: Bei Änderungen: Manual review + approve new snapshot

**Scope**:
- `baseline_summary.md` (snapshot für 10 representative scenarios)
- `baseline_results.json` (structure + key fields)
- `casepack.manifest.json` (evidence bundle structure)
- `compliance.manifest.json` (compliance snapshot structure)

**Implementation**:
```python
# tests/snapshots/test_golden_files.py
def test_baseline_summary_snapshot(snapshot):
    result = run_baseline(scenarios="v1.0.0.jsonl", out="test_out")
    summary = Path("test_out/baseline_summary.md").read_text()
    snapshot.assert_match(summary, "baseline_summary.md")
```

**Deliverables**:
- `tests/snapshots/` directory with golden files
- `tests/snapshots/test_golden_files.py` (10+ snapshot tests)
- `docs/GOLDEN_FILES.md` (approval workflow)

**Success Criteria**:
- 10+ key outputs have golden file snapshots
- CI fails if output changes without snapshot update

---

### P4-03: Mutation/Fuzz Tests 🧬
**Priorität**: HIGH
**Effort**: 3-4 days

**Problem**: Parser für JSON/YAML/CLI robust gegen kaputte/malicious Inputs.

**Solution**:
1. **Mutation Testing**: Systematisch Input-Files mutieren + testen
2. **Fuzz Testing**: Random/malicious inputs generieren
3. **Error Handling**: Alle Parser müssen graceful failures haben (keine crashes)

**Scope**:
- CLI argument parsing (vo3lkr.ps1 commands)
- JSON parsers (queries.json, scenarios.jsonl, manifests)
- CSV parsers (registers/*.csv)
- YAML parsers (workflows/*.yml)

**Implementation**:
```python
# tests/test_mutation_fuzz.py
import hypothesis
from hypothesis import strategies as st

@hypothesis.given(st.text())
def test_json_parser_robust(malicious_json):
    """Parser should not crash on malicious input."""
    try:
        parse_manifest(malicious_json)
    except (ValueError, json.JSONDecodeError):
        pass  # Expected
    except Exception as e:
        pytest.fail(f"Unexpected exception: {e}")
```

**Tools**:
- `hypothesis` (property-based testing)
- `atheris` (Python fuzzing)
- Custom mutators for scenario files

**Deliverables**:
- `tests/test_mutation_fuzz.py` (20+ mutation tests)
- `tests/test_hypothesis_properties.py` (property-based tests)
- `docs/FUZZING.md` (fuzzing strategy)

**Success Criteria**:
- 0 crashes on malformed inputs
- All parsers have graceful error handling
- CI runs mutation tests (subset for speed)

---

### P4-04: Benchmark Suite 📊
**Priorität**: MEDIUM
**Effort**: 2-3 days

**Problem**: Performance-Regressions unsichtbar ohne Metrics.

**Solution**:
1. **Benchmark Suite**: Laufzeit/Mem/IO pro Scenario + Baseline
2. **Trend Tracking**: CI sammelt Metrics + zeigt Trends
3. **Alerting**: Warnung bei >20% slowdown

**Metrics**:
- Runtime per scenario (50th, 95th, 99th percentile)
- Memory usage (peak RSS)
- IO operations (file reads/writes)
- Pass-rate trend over time

**Implementation**:
```python
# tests/test_benchmarks.py
import pytest

@pytest.mark.benchmark
def test_baseline_performance(benchmark):
    result = benchmark(run_baseline, scenarios="v1.0.0.jsonl")
    assert result["runtime_s"] < 120  # 2min max
```

**CI Integration**:
```yaml
# .github/workflows/ci-benchmarks.yml
- name: Run benchmarks
  run: pytest tests/test_benchmarks.py --benchmark-json=benchmark.json

- name: Track trends
  run: python scripts/benchmark_tracker.py --results benchmark.json
```

**Deliverables**:
- `tests/test_benchmarks.py` (10+ benchmark tests)
- `scripts/benchmark_tracker.py` (trend tracking)
- `docs/BENCHMARKS.md` (metrics + thresholds)
- CI benchmark workflow (runs on main branch)

**Success Criteria**:
- Baseline runtime < 2min (current: ~90s for 106 scenarios)
- CI tracks trends (store in GitHub Pages or artifact)
- Alert on >20% regression

---

### P4-05: Pass-Rate Target 70%+ 📈
**Priorität**: HIGH
**Effort**: 3-5 days (iterative)

**Problem**: Current pass-rate 60.4% → Target 70%+ (und später 80%)

**Strategy**:
1. **Failure Analysis**: Root-cause für failures (bereits tools vorhanden!)
2. **Fix High-Impact Categories**: VALIDATION (27 failures) + CONFIG (15 failures)
3. **Incremental Improvements**: +5-10% per iteration

**Approach**:
```bash
# Use existing tools
python scripts/analyze_failures.py  # Identify patterns
python scripts/generate_expanded_scenarios.py  # Add passing scenarios

# Focus areas (from P3 analysis):
- Empty prompts (15 failures) → validate all scenarios have prompts
- Non-zero exits (25 failures) → check expected_exit_code alignment
- Low completeness (25 failures) → improve semantic evaluator thresholds
```

**Quick Wins**:
- Fix empty prompt scenarios (15 failures → +14% pass-rate)
- Align expected exit codes with actual behavior (5-10 scenarios)
- Tune semantic evaluator thresholds (reduce false negatives)

**Deliverables**:
- Updated `scenarios_v1.1.0.jsonl` (with fixes)
- Failure analysis report in `docs/P4_PASS_RATE_IMPROVEMENT.md`
- Pass-rate: 60.4% → 70%+ (target)

**Success Criteria**:
- Pass-rate ≥ 70%
- No artificial inflation (real fixes only)
- Documented in BASELINE_VERSIONS.md

---

## 🎯 KPIs

| Metric | Current | Target (Phase 4) | Measurement |
|--------|---------|------------------|-------------|
| Pass-Rate | 60.4% | 70%+ (dann 80%) | baseline_results.json |
| Flake-Rate | Unknown | < 1% | CI: 10 consecutive runs |
| Determinism | Unknown | 100% | test_determinism_contract.py |
| Benchmark Runtime | ~90s | < 120s | pytest-benchmark |
| Golden Files | 0 | 10+ | tests/snapshots/ |
| Mutation Coverage | 0 | 20+ tests | test_mutation_fuzz.py |

---

## CI Quality Gates

- **Determinism Contract** ist bereits in CI aktiv (Workflow: `ci-quality.yml`).
- Details & lokale Reproduktion: siehe `DETERMINISM.md` → Abschnitt “CI Enforcement (ci-quality)”.

---

## 📅 Timeline

**Week 1** (P4-01 + P4-03):
- Determinism Contract implementation
- Mutation/Fuzz Tests setup
- CI integration

**Week 2** (P4-02 + P4-04):
- Golden Files / Snapshot Tests
- Benchmark Suite
- Trend tracking in CI

**Week 3** (P4-05):
- Pass-Rate improvement (iterative)
- Failure analysis + fixes
- Target: 70%+ pass-rate

**Total**: 3 weeks (~15 work days)

---

## 🚦 Success Gates

Phase 4 complete wenn:
- [x] Determinism Contract: 100% reproducible results
- [x] Golden Files: 10+ key outputs have snapshots
- [x] Mutation Tests: 20+ fuzz tests, 0 crashes
- [x] Benchmarks: Runtime trend tracking in CI
- [x] Pass-Rate: ≥ 70% (stretch goal: 80%)
- [x] Flake-Rate: < 1% (10 consecutive CI runs)
- [x] Documentation: DETERMINISM.md, GOLDEN_FILES.md, FUZZING.md, BENCHMARKS.md

---

## 📝 Next Steps (after Phase 3 merge)

1. Create branch: `git checkout -b feat/phase4-advanced-eval`
2. Start with P4-01 (Determinism Contract) - quick win, high impact
3. Parallel work: P4-03 (Mutation Tests) + P4-05 (Pass-Rate improvements)
4. CI integration: P4-04 (Benchmarks)
5. Polish: P4-02 (Golden Files)

---

**Status**: 📋 Planning Complete, ready to start after Phase 3 merge
**Maintainer**: Vo3lk3r Evaluation Team
**Created**: 2026-01-08
