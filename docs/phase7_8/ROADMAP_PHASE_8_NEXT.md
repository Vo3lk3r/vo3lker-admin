# 🗺️ Roadmap: Phase 8+ — Next Horizon

**Current Status**: Phases 6D + 7 Complete ✅
**System State**: Performance governance fully integrated into CI/CD pipeline
**Ready For**: Phase 8 — Runner Integration (evaluator performance metrics)

---

## 📍 Where We Are

### Completed Infrastructure (26/26 tests, 0.43s)

| Phase | Component | Status | Tests | Docs |
|-------|-----------|--------|-------|------|
| 6D | PerformanceMetrics framework | ✅ Complete | 20 | 600+ lines |
| 7 | Pipeline integration (verify tracking) | ✅ Complete | 6 | 410 lines |
| 7 | Nightly history tracking (30-day) | ✅ Complete | — | — |
| 7 | Interactive Plotly dashboard | ✅ Complete | — | — |

### Current Capabilities

✅ **Measure**: Verify command auto-collects verify_total_seconds, hashing_seconds, files_hashed_count, cache_hit_rate
✅ **Track**: Nightly script appends to 30-day rolling history (performance_history.json)
✅ **Alert**: Dashboard visualizes trends with 4 governance triggers (P95 regression, hashing ratio, cache hit rate)
✅ **Govern**: Objective decisions based on metrics (no guessing, no bikeshedding)

---

## 🎯 Phase 8: Runner Integration (Evaluator Performance Metrics)

**Goal**: Extend performance tracking to evaluation pipeline
**Effort**: 3-4 hours
**Expected Outcome**: Complete performance observability across all verification steps

### 8.1 Evaluator Performance Collection

**What**: Update `eval/runner.py` to measure evaluator execution time
**Why**: Understand evaluation bottlenecks (which evaluators are slow?)
**How**:

```python
# Current (Phase 7)
result = evaluator.evaluate(...)

# Phase 8 (add timing)
start_time = time.time()
result = evaluator.evaluate(...)
evaluator_duration = time.time() - start_time

# Collect into EvaluatorResult
evaluator_result = {
    "name": "step_accuracy",
    "pass_rate": 0.92,
    "duration_seconds": evaluator_duration,  # ← NEW
    "violations": [...],
}
```

**Metric**: `evaluator_durations` dict with per-evaluator timing

### 8.2 Performance Evaluator Extension

**What**: Create 4th evaluator for performance governance
**Why**: Integrate performance checks into evaluation suite
**How**:

```python
# eval/evaluators/performance_governance_evaluator.py

class PerformanceGovernanceEvaluator:
    """Evaluate performance against governance triggers"""

    def evaluate(self, runner_metrics):
        """Check for trigger violations"""
        triggers = GovernanceTriggers.check_triggers(runner_metrics)

        return {
            "name": "performance_governance",
            "pass": len(triggers["violations"]) == 0,
            "violations": triggers["violations"],
            "recommendations": triggers["recommendations"],
        }
```

**Integration**: Run automatically as step 10 of eval workflow

### 8.3 Evaluation History Tracking

**What**: Extend history tracking to include evaluation metrics
**Why**: See how evaluation performance trends over time
**Data**: evaluation_durations, per-evaluator pass rates, trigger violations

```python
# Extended PerformanceMetrics for Phase 8
metrics_v2 = PerformanceMetrics(
    # Phase 7 (verify timing)
    verify_total_seconds=13.5,
    hashing_seconds=5.2,
    files_hashed_count=1024,
    cache_hit_rate=87.3,

    # Phase 8 (evaluation timing)
    step_accuracy_seconds=0.123,      # ← NEW
    data_integrity_seconds=0.087,     # ← NEW
    completion_rate_seconds=0.105,    # ← NEW
    performance_governance_seconds=0.034,  # ← NEW
    eval_total_seconds=0.349,         # ← NEW
)
```

### 8.4 Extended Dashboard

**What**: Add evaluation performance section to dashboard
**Charts**:
- Evaluator duration trend (which evaluator is slowest?)
- Evaluator pass-rate comparison (which evaluator has failures?)
- Governance violation timeline (when did regressions occur?)

```html
<!-- New chart section -->
<div id="evaluator-durations-chart"></div>
<div id="evaluator-pass-rates-chart"></div>
<div id="governance-violations-timeline-chart"></div>
```

---

## 🎯 Phase 9: Team Automation & Alerting

**Goal**: Make performance monitoring automatic and actionable for teams
**Effort**: 2-3 hours

### 9.1 Nightly Automation Scheduling

**What**: Automate nightly history tracking + dashboard generation
**Options**:
- GitHub Actions (if repo is public/org)
- Cron job (if on-prem CI/CD)
- Windows Task Scheduler (if local dev)

```yaml
# .github/workflows/nightly-performance.yml
name: Nightly Performance Tracking

on:
  schedule:
    - cron: '0 2 * * *'  # 2 AM daily

jobs:
  track_performance:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Track performance history
        run: python tools/track_performance_history.py
      - name: Generate dashboard
        run: python tools/performance_dashboard.py
      - name: Commit changes
        run: git commit -am "chore: nightly performance tracking" || true
```

### 9.2 Alert Integration

**What**: Send alerts on governance trigger violations
**Channels**:
- Email (for detailed metrics)
- Slack webhook (for quick notifications)
- GitHub Discussions (for team discussion)

```python
# tools/performance_alerts.py

def send_slack_alert(triggers, history):
    """Send Slack message if triggers violated"""
    if not triggers["violations"]:
        return

    message = f"""
    ⚠️ Performance Governance Alert

    Violations:
    {format_violations(triggers["violations"])}

    Recommendations:
    {format_recommendations(triggers["recommendations"])}

    View dashboard: {dashboard_url}
    """

    slack_webhook.post(message)
```

### 9.3 Team Documentation

**What**: Create team-facing documentation
**Content**:
- How to read the performance dashboard
- What different alert colors mean
- How to investigate a P95 regression
- Optimization strategy (Stufe A → B → C)

---

## 🎯 Phase 10: Advanced Analytics (Optional)

**Goal**: Predictive insights for capacity planning
**Effort**: 4-6 hours (optional, lower priority)

### 10.1 Trend Analysis

**What**: Calculate 30-day trends (going up? going down?)
**Why**: Detect slow degradation before it becomes a problem

```python
from scipy import stats

# Linear regression on 30-day history
slope, intercept, r_value = stats.linregress(days, verify_times)

if slope > 0.1:  # Verify time increasing by 0.1s/day
    alert("⚠️ Verify time trending upward (+{:.2f}s/day)")
```

### 10.2 Anomaly Detection

**What**: Find outliers in performance data
**Why**: Detect "one-off" blips vs real regressions

```python
# Isolation Forest for anomaly detection
anomalies = detect_anomalies(performance_history)
# Returns list of {timestamp, metric, deviation_std}
```

### 10.3 Capacity Forecasting

**What**: Predict when we'll exceed budgets (verify >15s)
**Why**: Plan optimization work before it becomes critical

```python
# Extrapolate trend 30 days forward
if slope > 0 and intercept + (30 * slope) > 15.0:
    alert("📊 Verify time will exceed 15s CI budget in 30 days")
    alert("→ Recommend Stufe A optimization (cache/denylist)")
```

---

## 📊 Recommended Priority Order

### Tier 1: Critical (Must Have)
1. ✅ **Phase 6D**: Performance metrics framework (DONE)
2. ✅ **Phase 7**: Pipeline integration (DONE)
3. **Phase 8**: Runner integration (NEXT)
4. **Phase 9**: Nightly automation (HIGH)

### Tier 2: Important (Should Have)
- Phase 9: Alert integration (Slack/email)
- Dashboard deployment to team wiki
- Team training on metrics interpretation

### Tier 3: Nice to Have (Could Have)
- Phase 10: Trend analysis (anomaly detection)
- Phase 10: Capacity forecasting
- Advanced ML-based recommendations

---

## 🚀 Getting Started: Phase 8

### Step 1: Update eval/runner.py (30 mins)

```python
# Add timing to evaluator execution
evaluators_timing = {}

for evaluator in evaluators:
    start = time.time()
    result = evaluator.evaluate(...)
    evaluators_timing[evaluator.name] = time.time() - start
```

### Step 2: Create PerformanceGovernanceEvaluator (45 mins)

```python
# eval/evaluators/performance_governance_evaluator.py
from src.performance_metrics import GovernanceTriggers

class PerformanceGovernanceEvaluator:
    def evaluate(self, metrics):
        triggers = GovernanceTriggers.check_triggers(metrics)
        return {
            "pass": len(triggers["violations"]) == 0,
            "violations": triggers["violations"],
        }
```

### Step 3: Integrate into Runner (45 mins)

```python
# eval/runner.py
perf_gov_evaluator = PerformanceGovernanceEvaluator()
perf_gov_result = perf_gov_evaluator.evaluate(metrics)
results["performance_governance"] = perf_gov_result
```

### Step 4: Extend Dashboard (60 mins)

Add new chart sections for evaluator performance

### Step 5: Test (30 mins)

```bash
pytest tests/test_phase8_runner_integration.py -v
```

**Total Time**: ~3-4 hours ✓

---

## 💡 Design Considerations for Phase 8

### 1. Metrics Compatibility

**Current**: PerformanceMetrics has 7 fields (verify_total_seconds, hashing_seconds, etc.)
**Phase 8**: Add eval timing fields (step_accuracy_seconds, etc.)
**Solution**: Use optional fields with backward compatibility

```python
@dataclass
class PerformanceMetrics:
    # Phase 7 (required)
    verify_total_seconds: float
    hashing_seconds: float
    files_hashed_count: int
    cache_hit_rate: float

    # Phase 8 (optional, default to None)
    eval_step_accuracy_seconds: float | None = None
    eval_data_integrity_seconds: float | None = None
    # ...
```

### 2. History Compatibility

**Current**: performance_history.json stores Phase 7 metrics
**Phase 8**: New runs include eval timing (backward compatible)
**Solution**: Use .get() with defaults when loading old runs

```python
# Loading from history
verify_time = run["metrics"].get("verify_total_seconds", 0)
eval_time = run["metrics"].get("eval_step_accuracy_seconds", None)
```

### 3. Trigger Extension

**Current**: Triggers check verify_total_seconds (P95 regression)
**Phase 8**: Also check eval durations
**Solution**: Add eval-specific triggers (optional)

```python
triggers = [
    ("verify_p95_regression", lambda m: p95_check(m.verify_total_seconds)),
    ("eval_performance", lambda m: eval_perf_check(m.eval_total_seconds)),
    # ... existing triggers ...
]
```

---

## ✅ Success Criteria for Phase 8

- [ ] eval/runner.py collects evaluator timing for all 4 evaluators
- [ ] PerformanceGovernanceEvaluator created and integrated
- [ ] Performance metrics tracked in evaluation history
- [ ] Extended dashboard shows evaluator performance
- [ ] All Phase 8 tests passing (target: 8-10 new tests)
- [ ] Documentation updated (PHASE8_COMPLETE.md)
- [ ] Backward compatibility maintained (Phase 7 data still works)

---

## 📞 Questions?

### For Phase 8 Design
- How to handle eval timing with variable test datasets?
  → Solution: Normalize by dataset size (evaluations/second)

- What if evaluators run in parallel?
  → Solution: Track wall-clock time vs CPU time separately

- Should we track memory usage?
  → Solution: Add optional metrics (memory_peak_mb) for Phase 10

---

## 🎯 Long-Term Vision

**Year 1** (Phases 6D-9): Objective governance framework
- ✅ Minimal metrics (4 core + 2 derived)
- ✅ Objective triggers (no guessing)
- ✅ Data-driven optimization
- ✅ Nightly automation
- ✅ Team dashboarding

**Year 2** (Phases 10+): Advanced analytics
- Trend analysis & anomaly detection
- Capacity forecasting
- ML-based recommendations
- Distributed tracing integration
- Cost optimization

---

**Status**: ✅ Ready to proceed with Phase 8
**Effort Estimate**: 3-4 hours
**Complexity**: Medium (extends existing patterns)
**Risk**: Low (backward compatible, well-tested framework)

---

*Next action: Start Phase 8 implementation when ready.*
