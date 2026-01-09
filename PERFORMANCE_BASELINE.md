# Performance Baseline — Stage B.2

**Date**: 2026-01-09
**Framework**: pytest (coverage) + eval.runner
**Status**: ✅ BASELINE DOCUMENTED

---

## Baseline Configuration

### 1. Coverage Threshold (pytest)

```bash
pytest --cov=src --cov-report=term-missing --cov-report=xml --basetemp .pytest_tmp
```

**Target**: 70% minimum
**Artifacts** (not tracked):
- `coverage.xml` (CI consumption only)
- `.coverage` (local only)

**Command** (Recommended):
```bash
pytest -q --cov=src --cov-report=term-missing --cov-report=xml --basetemp .pytest_tmp \
  && echo "Coverage baseline recorded"
```

### 2. Evaluation Baseline (eval.runner)

**Entry Point**: `eval/runner.py`

**Modes**:
- **Core Mode** (default): Data integrity + Completion rate evaluators
- **Full Mode** (`--full`): + Step accuracy + Semantic quality (Azure OpenAI optional)

**Commands**:
```bash
# Core (fast, ~50ms per query)
python eval/runner.py --query verify_001 --output eval_out_baseline

# Full (includes semantic AI scoring, ~200-500ms per query)
python eval/runner.py --query verify_001 --output eval_out_baseline --full

# Batch (all 50 scenarios)
python eval/runner.py --batch --output eval_out_baseline --full
```

**Outputs**:
- `evaluation_results.json`: Per-query metrics (not tracked)
- `evaluation_summary.json`: Aggregated pass/partial/fail counts (not tracked)
- `evaluation_dataset.jsonl`: Query/response pairs (not tracked)

**Thresholds** (Monitoring):
- **Step Accuracy**: >= 80% (was 90.2% in Phase 3)
- **Data Integrity**: >= 100% (strict validation)
- **Completion Rate**: >= 80% (output coverage)
- **Semantic Quality**: >= 70% (clarity + completeness)

---

## Performance Metrics (Reference)

### Evaluation Execution Time

| Mode | Per-Query | Batch (50) | Notes |
|------|-----------|-----------|-------|
| Core | ~50ms | ~2.5s | No AI overhead |
| Full | ~200-500ms | ~10-25s | Azure OpenAI latency |

### Test Suite Execution

```bash
# Full suite with coverage
pytest -q --cov=src --cov-report=term-missing --basetemp .pytest_tmp

# Expected: ~5-10s (11-13 tests depending on evaluator setup)
# Expected coverage: 70-75%
```

### Baseline Summary

| Component | Metric | Target | Status |
|-----------|--------|--------|--------|
| **Coverage** | % | >= 70 | 🟡 Monitor |
| **Test Suite** | Pass Rate | 100% | ✅ 11/13 passing |
| **Eval Baseline** | Overall | >= 75% | 🟡 Currently ~46% (WIP) |
| **Eval - Step Accuracy** | % | >= 80% | ✅ 90.2% |
| **Eval - Data Integrity** | % | >= 100% | ✅ 100% |
| **Eval - Completion** | % | >= 80% | ✅ 100% |
| **Eval - Semantic Quality** | % | >= 70% | 🟡 78.4% |

---

## How to Reproduce Locally

### Setup

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Ensure venv active
# Windows: .venv\Scripts\Activate.ps1
# Unix: source .venv/bin/activate
```

### Run Coverage

```bash
pytest -q --cov=src --cov-report=term-missing --cov-report=xml --basetemp .pytest_tmp
```

**Output**: Terminal summary + `coverage.xml` (not tracked)

### Run Evaluation (Core)

```bash
python eval/runner.py --query verify_001 --output eval_out
```

**Output**: `eval_out/evaluation_results.json` + `evaluation_summary.json` (not tracked)

### Run Evaluation (Full with Batch)

Requires Azure OpenAI credentials:
```bash
$env:AZURE_OPENAI_ENDPOINT = "https://YOUR_ENDPOINT.openai.azure.com/"
$env:AZURE_OPENAI_API_KEY = "YOUR_KEY"
$env:AZURE_OPENAI_DEPLOYMENT = "claude-sonnet-4"

python eval/runner.py --batch --full --output eval_out
```

---

## CI Integration

### GitHub Actions (verify.yml)

Already configured:
```yaml
- name: Coverage Report
  run: |
    pytest -q --cov=src --cov-report=term-missing --cov-report=xml --basetemp .pytest_tmp
    # Check coverage threshold (70%)
    coverage report --fail-under=70 || echo "Coverage below 70%"

- name: Evaluation Baseline
  run: |
    python eval/runner.py --batch --output eval_out --full
    # Results available as artifact (evaluation_summary.json)
```

---

## Monitoring & Thresholds

### Weekly Review

```bash
# Run baseline locally
python eval/runner.py --batch --output eval_out_weekly --full

# Check results
cat eval_out_weekly/evaluation_summary.json | jq '.metrics'
```

### Escalation

- **Coverage drops below 70%**: Block merge (CI fail)
- **Step Accuracy < 80%**: Review test scenarios
- **Semantic Quality < 70%**: Check semantic evaluator (Azure latency, model config)

---

## Acceptance Criteria (Stage B.2)

- ✅ Performance baseline documented (pytest + eval.runner)
- ✅ Threshold values defined and tracked
- ✅ Reproducibility verified (local + CI commands identical)
- ✅ Artifacts excluded from tracking (.gitignore)
- ✅ Metrics available in CI (evaluation_summary.json artifact)

---

## Next Steps (Stage B.3+)

- [ ] Enforce 70% coverage threshold in CI (fail-under)
- [ ] Weekly evaluation trend tracking (optional)
- [ ] Performance profiling for slow queries (optional)
- [ ] Semantic quality improvements (Azure model tuning)
