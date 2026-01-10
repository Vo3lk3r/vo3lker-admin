# ⚡ QUICK REFERENCE: Phase 7 Integration & Phase 8 Start

**For**: Developers, CI/CD teams, project leads
**Use**: During implementation, deployment, and Phase 8 kickoff

---

## 🚀 PHASE 7: Immediate Actions (Post-Merge)

### 1. Verify Installation (after merge to main)

```bash
# Clone/Pull latest main
git switch main && git pull

# Run full test suite (should pass)
.\.venv\Scripts\python.exe -m pytest tests/ -q --tb=line
# Expected: 26 passed in ~0.43s ✅

# Run verify command locally (Windows)
pwsh -NoProfile -ExecutionPolicy Bypass -File .\vo3lkr.ps1 -Command verify
# Expected: PERFORMANCE_SUMMARY.json in output/ ✅
```

### 2. Generate First Dashboard (local)

```bash
# Create test history (if needed)
.\.venv\Scripts\python.exe -c @"
import json
from pathlib import Path
from datetime import datetime, timedelta

history = {"runs": []}
for i in range(30):
    ts = (datetime.now() - timedelta(days=29-i)).isoformat()
    history["runs"].append({
        "timestamp": ts,
        "metrics": {
            "verify_total_seconds": 10 + (i%5)*0.5,
            "hashing_seconds": 4 + (i%3)*0.3,
            "files_hashed_count": 200 + (i%100),
            "cache_hit_rate": 75 + (i%20)
        }
    })
Path("output/performance_history.json").write_text(json.dumps(history, indent=2))
"@

# Generate dashboard
.\.venv\Scripts\python.exe tools/performance_dashboard.py --verbose
# Expected: HTML in output/performance_dashboard.html ✅

# View in browser
start output/performance_dashboard.html
```

### 3. Setup Nightly Tracking (if using GitHub Actions)

```yaml
# .github/workflows/nightly-performance-tracking.yml
name: Nightly Performance Tracking

on:
  schedule:
    - cron: '0 2 * * *'  # 2 AM UTC daily

jobs:
  track:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install -e .

      - name: Track performance history
        run: |
          python tools/track_performance_history.py \
            --summary output/PERFORMANCE_SUMMARY.json \
            --history output/performance_history.json

      - name: Generate dashboard
        run: python tools/performance_dashboard.py

      - name: Commit & push history
        run: |
          git config user.name "bot"
          git config user.email "bot@example.com"
          git add output/performance_history.json
          git commit -m "chore: nightly performance tracking" || true
          git push || true
```

### 4. Monitor Governance Alerts

**Where to look**: `output/performance_dashboard.html` (after any verify run)

**Alert Types**:
- 🔴 **P95 Regression**: Current verify > 1.5× 7-day average
- 🟠 **Hashing Ratio High**: Hashing > 60% of verify time
- 🟡 **Cache Hit Rate Low**: Cache hit rate < 70%

**When alert triggers**: Check PERFORMANCE_SUMMARY.json for details

```bash
cat output/PERFORMANCE_SUMMARY.json | grep -A 10 governance
```

---

## 📋 PHASE 8: Detailed Implementation (When Ready)

### Phase 8.1: Evaluator Timing (1-2 hours)

**What to modify**: `eval/runner.py`

```python
# Add to runner main loop
import time

evaluator_durations = {}
for evaluator in evaluators:
    start_time = time.perf_counter()
    result = evaluator.evaluate(...)
    duration = time.perf_counter() - start_time
    evaluator_durations[evaluator.name] = duration

# Add to evaluation_summary.json output
eval_summary["evaluator_durations"] = evaluator_durations
eval_summary["eval_total_seconds"] = sum(evaluator_durations.values())
```

**Tests to add** (3):
- `test_evaluator_timing_collected`
- `test_eval_total_seconds_calculated`
- `test_timing_backward_compat`

---

### Phase 8.2: PerformanceGovernanceEvaluator (2-3 hours)

**Create file**: `eval/evaluators/performance_governance_evaluator.py`

```python
from src.performance_metrics import GovernanceTriggers

class PerformanceGovernanceEvaluator:
    def evaluate(self, metrics: dict) -> dict:
        triggers = GovernanceTriggers.check_triggers(metrics)
        return {
            "name": "performance_governance",
            "pass": len(triggers.get("violations", [])) == 0,
            "violations": triggers.get("violations", []),
            "recommendations": triggers.get("recommendations", []),
            "status": "warn-only",  # Phase 8: warn, Phase 9+: gating
        }
```

**Integrate into runner**:
```python
perf_gov_eval = PerformanceGovernanceEvaluator()
perf_gov_result = perf_gov_eval.evaluate(runner_metrics)
results["performance_governance"] = perf_gov_result
```

**Tests to add** (4):
- `test_perf_gov_eval_no_violations`
- `test_perf_gov_eval_detects_p95_regression`
- `test_perf_gov_eval_detects_hashing_ratio`
- `test_perf_gov_eval_detects_cache_ratio`

---

### Phase 8.3: History Extension (2 hours)

**Modify**: `src/performance_metrics.py`

```python
@dataclass
class PerformanceMetrics:
    # Phase 7 (required)
    verify_total_seconds: float
    hashing_seconds: float
    files_hashed_count: int
    cache_hit_rate: float

    # Phase 8 (optional, new)
    eval_step_accuracy_seconds: float | None = None
    eval_data_integrity_seconds: float | None = None
    eval_completion_rate_seconds: float | None = None
    eval_performance_governance_seconds: float | None = None
    eval_total_seconds: float | None = None
```

**Tests to add** (3):
- `test_history_append_with_eval_timing`
- `test_history_load_mixed_old_new`
- `test_history_eval_field_defaults`

---

### Phase 8.4: Dashboard Expansion (2-3 hours)

**Add to**: `tools/performance_dashboard.py`

**3 New Charts**:

1. **Evaluator Durations Trend**
   ```python
   # X: timestamp, Y: seconds, 4 traces (step_accuracy, data_integrity, completion_rate, perf_gov)
   # Budget lines: 0.3s (warning), 0.5s (critical)
   ```

2. **Evaluator Pass-Rates Comparison**
   ```python
   # Bar chart, X: evaluator, Y: pass rate %, target: 95%
   ```

3. **Governance Violations Timeline**
   ```python
   # Line chart, X: timestamp, Y: violation count, highlights when violations occurred
   ```

**Tests to add** (2):
- `test_dashboard_includes_evaluator_charts`
- `test_dashboard_shows_eval_alerts`

---

## ✅ PHASE 8 CHECKLIST

### Before You Start Phase 8

- [ ] Phase 7 merged to main
- [ ] All 26 tests passing locally
- [ ] `output/performance_history.json` exists (from Phase 7 verify runs)
- [ ] `tools/track_performance_history.py` working (test it once)

### During Phase 8 (Per Sub-Phase)

- [ ] Create feature branch: `git switch -c feat/phase-8.X-...`
- [ ] Make changes (code + tests)
- [ ] Run tests: `pytest tests/test_*.py -q`
- [ ] Commit: `git commit -m "feat(phase8.X): ..."`
- [ ] Push: `git push -u origin feat/phase-8.X-...`
- [ ] Create PR: `gh pr create --fill`
- [ ] Merge after checks: `gh pr merge <PR> --squash`

### After Phase 8 Complete

- [ ] Tag release: `git tag v0.5.0-phase8`
- [ ] Create PHASE8_COMPLETE.md
- [ ] Update ROADMAP_PHASE_8_NEXT.md → mark complete
- [ ] Update this quick reference for Phase 9

---

## 🎯 COMMON PATTERNS

### Pattern 1: Add Metric Field to History

```python
# 1. Add to PerformanceMetrics dataclass
@dataclass
class PerformanceMetrics:
    new_metric_seconds: float | None = None

# 2. Update append_to_history (automatic)
# 3. Update dashboard (add chart)
# 4. Add test for backward compat
def test_history_load_without_new_field():
    old_run = {"metrics": {...}}  # new_metric missing
    metrics = PerformanceMetrics.from_dict(old_run["metrics"])
    assert metrics.new_metric_seconds is None  # OK
```

### Pattern 2: Add Governance Trigger

```python
# 1. Add to GovernanceTriggers.check_triggers()
triggers_violated.append({
    "type": "new_trigger",
    "message": "...",
    "severity": "high|medium|low"
})

# 2. Add recommendation
recommendations.append({
    "action": "Optimize X",
    "reason": "Trigger violated"
})

# 3. Add test
def test_new_trigger_detected():
    metrics = PerformanceMetrics(new_metric_seconds=99.0)  # breach
    result = GovernanceTriggers.check_triggers(metrics)
    assert "new_trigger" in [t["type"] for t in result["violations"]]
```

### Pattern 3: Add Dashboard Chart

```python
# 1. Load data from history
history = load_performance_history(days=30)
new_metric_values = [r["metrics"].get("new_metric_seconds") for r in history["runs"]]

# 2. Build Plotly trace
trace = {
    "x": timestamps,
    "y": new_metric_values,
    "name": "New Metric",
    "type": "scatter"
}

# 3. Add to figure
fig.add_trace(trace)

# 4. Add test
def test_dashboard_includes_new_metric_chart():
    html = generate_performance_dashboard(...)
    assert "New Metric" in html
    assert "new-metric-chart" in html
```

---

## 🔧 TROUBLESHOOTING

### Tests Failing After Merge?

```bash
# Make sure .venv is activated and requirements installed
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m pytest tests/ -q
```

### Dashboard Not Generating?

```bash
# Check history file exists
Test-Path output/performance_history.json

# Run manually with verbose
.\.venv\Scripts\python.exe tools/performance_dashboard.py --verbose

# Check for errors
$? # Should be $true
```

### Governance Alerts Spamming?

**Phase 7**: Normal (no dedup yet)
**Phase 9**: Add cooldown + dedup-keys

```python
# Phase 9 pattern
dedup_key = f"{trigger_type}|{severity}"
alert_if_not_recently_sent(dedup_key, cooldown_hours=24)
```

---

## 📞 SUPPORT MATRIX

| Question | Answer | Evidence |
|----------|--------|----------|
| Is Phase 7 ready? | Yes, 100% | 26 tests, no blockers |
| When to merge? | Now | FINAL_MERGE_ASSESSMENT.md |
| When to start Phase 8? | Anytime (after merge) | MERGE_READINESS_&_PHASE_8_PLAN.md |
| How long Phase 8? | 7-10 hours, 4 phases | Detailed breakdown in guide |
| Phase 8 risk? | Low | All sub-phases 🟢 LOW |
| Next after Phase 8? | Phase 9 (nightly automation) | ROADMAP_PHASE_8_NEXT.md |

---

## 📚 RELATED DOCUMENTS

- **Comprehensive**: [MERGE_READINESS_&_PHASE_8_PLAN.md](MERGE_READINESS_&_PHASE_8_PLAN.md)
- **Executive**: [FINAL_MERGE_ASSESSMENT.md](FINAL_MERGE_ASSESSMENT.md)
- **Comparison**: [IST_ZUSTAND_vs_ROADMAP_MATRIX.md](IST_ZUSTAND_vs_ROADMAP_MATRIX.md)
- **Phase 7**: [PHASES_6D_7_COMPLETE.md](PHASES_6D_7_COMPLETE.md)
- **Next Steps**: [ROADMAP_PHASE_8_NEXT.md](ROADMAP_PHASE_8_NEXT.md)

---

**Last Updated**: January 10, 2026
**Valid For**: Phase 7 (production) + Phase 8 (implementation)
