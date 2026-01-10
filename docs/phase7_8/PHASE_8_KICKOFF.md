# 🚀 PHASE 8 KICKOFF GUIDE

**Status**: Ready to start immediately after Phase 7 merge
**Effort**: 7-10 hours across 2 PRs
**Risk Level**: 🟢 All LOW
**Approval**: ✅ APPROVED - proceed with implementation

---

## 📋 QUICK REFERENCE

### What Phase 8 Does
Extends Phase 7 performance metrics with:
1. **Individual evaluator timing** (which evaluator is slow?)
2. **Automated governance enforcement** (warn on regressions)
3. **History compatibility** (stores eval timing in 30-day rolling log)
4. **Dashboard visualization** (see trends + alerts)

### Success Criteria
- [ ] 26 existing tests still passing
- [ ] 12 new tests added (6-8 in PR1, 5-6 in PR2)
- [ ] All tests passing (0.5-0.8s total)
- [ ] No breaking changes to Phase 6D/7
- [ ] Documentation updated

---

## 🔄 TWO-PR STRATEGY

### PR 1: Evaluator Timing + Governance (6-8 hours)

**What**: Add evaluator-level performance tracking and warn-only governance evaluator

**Where**:
- `eval/runner.py` - Add timing collection
- `eval/evaluators/performance_governance_evaluator.py` - NEW
- `tests/` - 6-8 new tests

**Tests**:
- `test_evaluator_timing_collected.py` - Verify timing dict populated
- `test_evaluator_timing_totals.py` - Verify total calculation
- `test_governance_evaluator_no_violations.py` - Normal case
- `test_governance_evaluator_p95_regression.py` - Detect P95 trigger
- `test_governance_evaluator_hashing_high.py` - Detect hashing trigger
- `test_governance_evaluator_cache_low.py` - Detect cache trigger
- `test_governance_evaluator_warns_not_blocks.py` - Verify warn-only behavior
- `test_backward_compatibility_evaluator_durations.py` - Old data loads

**DoD**:
- evaluation_summary.json has `evaluator_durations` dict
- evaluation_summary.json has `eval_total_seconds`
- PerformanceGovernanceEvaluator exists and returns (status, violations, recommendations)
- Evaluator is 4th evaluator in runner (warn-only, doesn't block)
- All 6-8 tests passing
- No breaking changes

**Estimated Time**: 6-8 hours (implementation + tests + validation)

**Command**:
```bash
git switch -c feat/phase-8.1-8.2-evaluator-governance
# ... implement 8.1 + 8.2 ...
git add .
git commit -m "feat(phase8.1-8.2): evaluator timing + governance enforcement

- Add evaluator timing collection in eval/runner.py
- Create PerformanceGovernanceEvaluator (warn-only)
- Implement P95 regression, hashing, cache triggers
- Add 6-8 integration tests
- Backward compatible with Phase 6D/7 data"
git push -u origin feat/phase-8.1-8.2-evaluator-governance
gh pr create --title "feat(phase8.1-8.2): evaluator timing + governance" --body "Closes #phase-8.1-8.2"
```

---

### PR 2: History Extension + Dashboard Charts (5-6 hours)

**What**: Add eval timing to history, create new dashboard charts

**Where**:
- `src/performance_metrics.py` - Add optional eval fields
- `tools/track_performance_history.py` - Handle new fields
- `tools/performance_dashboard.py` - 3 new charts + alerts
- `tests/` - 5-6 new tests

**Tests**:
- `test_performance_metrics_eval_fields_optional.py` - Backward compat
- `test_history_append_eval_timing.py` - Eval fields stored
- `test_history_load_mixed_old_new.py` - Load mixed data
- `test_dashboard_evaluator_timing_chart.py` - New chart exists
- `test_dashboard_violations_timeline.py` - Violations chart
- `test_dashboard_pass_rates_chart.py` - Pass rate trends

**DoD**:
- PerformanceMetrics has optional `eval_*` fields (with None defaults)
- History append/load handles eval fields gracefully
- 3 new dashboard charts created
- All 5-6 tests passing
- Dashboard includes eval alerts section
- Backward compatible (loads Phase 6D data, shows defaults)

**Estimated Time**: 5-6 hours (fields + history logic + charts + tests)

**Command**:
```bash
git switch main
git pull
git switch -c feat/phase-8.3-8.4-history-dashboard
# ... implement 8.3 + 8.4 ...
git add .
git commit -m "feat(phase8.3-8.4): history extension + dashboard charts

- Add optional eval timing fields to PerformanceMetrics
- Update history append/load for backward compatibility
- Create 3 new dashboard charts (evaluator timing, violations, pass rates)
- Add eval alerts section to dashboard
- Add 5-6 integration tests
- Full backward compatibility with Phase 6D/7"
git push -u origin feat/phase-8.3-8.4-history-dashboard
gh pr create --title "feat(phase8.3-8.4): history + dashboard" --body "Closes #phase-8.3-8.4"
```

---

## ✅ CHECKLIST: BEFORE YOU START

- [ ] Phase 7 is merged to main
- [ ] Local main is up-to-date: `git switch main && git pull`
- [ ] Run baseline tests: `.\.venv\Scripts\python.exe -m pytest tests/ -q` → should show 26 passing
- [ ] Read [MERGE_READINESS_&_PHASE_8_PLAN.md](MERGE_READINESS_&_PHASE_8_PLAN.md) Section 5
- [ ] Understand PR strategy (PR 1 + PR 2, ~12 total tests)
- [ ] Have IDE open to `eval/runner.py`, `eval/evaluators/`, `tests/`

---

## 🎯 PHASE 8.1: EVALUATOR TIMING (1-2 hours)

### What to implement

In `eval/runner.py`, after evaluator loop:

```python
import time

evaluator_durations = {}

for evaluator in evaluators:
    start_time = time.perf_counter()

    result = evaluator.evaluate(
        query=query,
        response=response,
        ground_truth=ground_truth,
        # ... other params ...
    )

    duration = time.perf_counter() - start_time
    evaluator_durations[evaluator.name] = duration

    results.append({
        "evaluator": evaluator.name,
        "status": result.get("status"),
        "score": result.get("score", 0),
        "duration_seconds": duration,  # NEW
    })

# Add to summary
evaluation_summary["evaluator_durations"] = evaluator_durations
evaluation_summary["eval_total_seconds"] = sum(evaluator_durations.values())
```

### Tests to write

```python
def test_evaluator_timing_collected():
    # Run evaluators, verify evaluator_durations dict exists
    pass

def test_evaluator_timing_totals():
    # Verify sum of durations = eval_total_seconds
    pass

def test_backward_compatibility_old_summary():
    # Load Phase 6D summary without evaluator_durations
    # Should work fine (no crash)
    pass
```

---

## 🎯 PHASE 8.2: PERFORMANCEGOVERNANCEEVALUATOR (2-3 hours)

### What to implement

Create `eval/evaluators/performance_governance_evaluator.py`:

```python
from src.performance_metrics import GovernanceTriggers
from src.performance_metrics import PerformanceMetrics

class PerformanceGovernanceEvaluator:
    """4th evaluator - warn-only, detects performance regressions."""

    name = "performance_governance"

    def evaluate(self, query: dict, response: dict, **kwargs) -> dict:
        """
        Check if response performance metrics trigger governance rules.

        Args:
            query: Test query with expected outputs
            response: System response with performance data

        Returns:
            {
                "status": "pass" | "partial" | "fail",
                "score": 0.0-1.0,
                "violations": [...],
                "recommendations": [...],
                "severity": "info" | "warning" | "error",
            }
        """

        # Extract metrics from response
        metrics = response.get("performance_metrics", {})

        if not metrics:
            return {
                "status": "pass",
                "score": 1.0,
                "violations": [],
                "recommendations": [],
                "severity": "info",
            }

        # Convert to PerformanceMetrics dataclass
        perf = PerformanceMetrics(
            verify_total_seconds=metrics.get("verify_total_seconds", 0),
            hashing_seconds=metrics.get("hashing_seconds", 0),
            files_scanned=metrics.get("files_scanned", 0),
            cache_hit_rate=metrics.get("cache_hit_rate", 0),
            eval_step_accuracy_seconds=metrics.get("eval_step_accuracy_seconds"),
            eval_data_integrity_seconds=metrics.get("eval_data_integrity_seconds"),
        )

        # Check governance triggers
        triggers = GovernanceTriggers.check_triggers(
            verify_seconds=perf.verify_total_seconds,
            hashing_seconds=perf.hashing_seconds,
            files=perf.files_scanned,
            cache_hit_rate=perf.cache_hit_rate,
        )

        violations = []
        recommendations = []

        if triggers["p95_regression"]:
            violations.append("P95 regression detected (>50% vs 7-day avg)")
            recommendations.append("Check cache effectiveness, consider optimization")

        if triggers["hashing_high"]:
            violations.append("Hashing ratio high (>60% of verify time)")
            recommendations.append("Consider parallel hashing or file format optimization")

        if triggers["cache_low"]:
            violations.append("Cache hit rate low (<70%)")
            recommendations.append("Review cache invalidation strategy")

        # Status is always "warning" (never blocks, inform-only)
        status = "partial" if violations else "pass"
        score = max(0.5, 1.0 - (len(violations) * 0.2))

        return {
            "status": status,
            "score": score,
            "violations": violations,
            "recommendations": recommendations,
            "severity": "warning" if violations else "info",
        }
```

### Tests to write

```python
def test_governance_evaluator_no_violations():
    # Normal metrics → no violations
    pass

def test_governance_evaluator_p95_regression():
    # High verify time → detects P95
    pass

def test_governance_evaluator_hashing_high():
    # High hashing ratio → detects hashing
    pass

def test_governance_evaluator_warns_not_blocks():
    # Violations don't cause fail, only partial/warning
    pass
```

---

## 🎯 PHASE 8.3: HISTORY EXTENSION (2 hours)

### What to implement

In `src/performance_metrics.py`, update dataclass:

```python
@dataclass
class PerformanceMetrics:
    # Phase 7 (required)
    verify_total_seconds: float
    hashing_seconds: float
    files_scanned: int
    cache_hit_rate: float

    # Phase 8 (optional)
    eval_step_accuracy_seconds: float | None = None
    eval_data_integrity_seconds: float | None = None
    eval_completion_rate_seconds: float | None = None
    eval_semantic_quality_seconds: float | None = None
    eval_governance_seconds: float | None = None

    @property
    def eval_total_seconds(self) -> float:
        """Sum of all evaluator durations (if available)."""
        values = [
            self.eval_step_accuracy_seconds or 0,
            self.eval_data_integrity_seconds or 0,
            self.eval_completion_rate_seconds or 0,
            self.eval_semantic_quality_seconds or 0,
            self.eval_governance_seconds or 0,
        ]
        return sum(v for v in values if v is not None)
```

In `tools/track_performance_history.py`:

```python
def append_to_history(...):
    # Existing Phase 7 logic
    # ...

    # Handle Phase 8 optional fields
    for field in ["eval_step_accuracy_seconds", "eval_data_integrity_seconds", ...]:
        if field in metrics:
            entry[field] = metrics[field]
        else:
            entry[field] = None  # Default for backward compat

    history.append(entry)
    # Enforce 30-day rolling window
    # ...
```

### Tests to write

```python
def test_performance_metrics_eval_fields_optional():
    # Create metrics without eval fields → should work
    pass

def test_history_append_eval_timing():
    # Append metrics with eval fields → stored
    pass

def test_history_load_mixed_old_new():
    # Load history with mixed Phase 7 (no eval) + Phase 8 (with eval)
    # Should gracefully handle missing fields
    pass
```

---

## 🎯 PHASE 8.4: DASHBOARD CHARTS (2-3 hours)

### What to implement

In `tools/performance_dashboard.py`, add 3 new charts:

**Chart 1: Evaluator Duration Trend**
```python
# X: timestamps, Y: duration by evaluator
# Show which evaluator is slow over time
fig.add_trace(go.Scatter(
    x=history_dates,
    y=history["eval_governance_seconds"],
    name="Governance Evaluator",
    mode="lines+markers",
))
```

**Chart 2: Violations Timeline**
```python
# X: timestamps, Y: number of governance violations
# Show when regressions occurred
fig.add_trace(go.Bar(
    x=history_dates,
    y=[len(violations) for violations in history["violations"]],
    name="Violations",
))
```

**Chart 3: Pass Rates Comparison**
```python
# Show evaluator pass rates over time
for evaluator in evaluators:
    fig.add_trace(go.Scatter(
        x=history_dates,
        y=pass_rates[evaluator],
        name=f"{evaluator} Pass Rate %",
        mode="lines+markers",
    ))
```

### Tests to write

```python
def test_dashboard_evaluator_timing_chart():
    # Generate dashboard → chart exists, has data
    pass

def test_dashboard_violations_timeline():
    # Dashboard → violations chart created
    pass

def test_dashboard_pass_rates_chart():
    # Dashboard → pass rate trends visible
    pass
```

---

## 🚦 EXECUTION STEPS (Per PR)

### PR 1 Execution

```bash
# 1. Create branch
git switch main
git pull
git switch -c feat/phase-8.1-8.2-evaluator-governance

# 2. Implement Phase 8.1
# - Edit eval/runner.py
# - Add time.perf_counter() around evaluator.evaluate()
# - Collect evaluator_durations dict
# - Write 3 tests

# 3. Implement Phase 8.2
# - Create eval/evaluators/performance_governance_evaluator.py
# - Integrate into runner
# - Write 4 tests

# 4. Verify
.\.venv\Scripts\python.exe -m pytest tests/ -k "phase8" -v
# Should show ~7-8 new tests passing, all old tests still pass

# 5. Commit + Push
git add .
git commit -m "feat(phase8.1-8.2): ..."
git push -u origin feat/phase-8.1-8.2-evaluator-governance

# 6. Create PR
gh pr create --title "feat(phase8.1-8.2): evaluator timing + governance"
```

### PR 2 Execution (After PR1 Merged)

```bash
# 1. Create branch
git switch main
git pull
git switch -c feat/phase-8.3-8.4-history-dashboard

# 2. Implement Phase 8.3
# - Update src/performance_metrics.py (add optional fields)
# - Update tools/track_performance_history.py (handle new fields)
# - Write 3 tests

# 3. Implement Phase 8.4
# - Add 3 new charts to tools/performance_dashboard.py
# - Write 2 tests

# 4. Verify
.\.venv\Scripts\python.exe -m pytest tests/ -k "phase8" -v
# Should show ~5-6 new tests passing (8.3-8.4)

# 5. Commit + Push
git add .
git commit -m "feat(phase8.3-8.4): ..."
git push -u origin feat/phase-8.3-8.4-history-dashboard

# 6. Create PR
gh pr create --title "feat(phase8.3-8.4): history extension + dashboard charts"
```

---

## 🔍 VALIDATION CHECKLIST

After PR 1:
- [ ] 26 old tests still passing
- [ ] 6-8 new tests passing
- [ ] evaluation_summary.json has evaluator_durations
- [ ] evaluation_summary.json has eval_total_seconds
- [ ] PerformanceGovernanceEvaluator is 4th evaluator
- [ ] No breaking changes to Phase 6D/7 data

After PR 2:
- [ ] All 26 old + 12 new tests passing
- [ ] Optional eval fields in PerformanceMetrics
- [ ] History stores eval timing
- [ ] Dashboard shows 3 new charts
- [ ] Dashboard shows eval alerts
- [ ] Backward compatible (loads Phase 6D data)

---

## 🆘 TROUBLESHOOTING

### Tests failing after Phase 8.1?
- Check: evaluator_durations dict being populated?
- Check: time.perf_counter() wrapped around evaluator call?
- Check: PerformanceGovernanceEvaluator has correct status logic?

### History compatibility issue?
- Check: Appending None values gracefully?
- Check: Old Phase 7 data loads without crashing?
- Check: load_performance_history() handles missing eval fields?

### Dashboard chart missing data?
- Check: Dashboard code pulling from correct history keys?
- Check: Dates and values aligned (same length)?
- Check: Plotly traces added to figure?

---

## 📞 QUESTIONS?

See:
- [MERGE_READINESS_&_PHASE_8_PLAN.md](MERGE_READINESS_&_PHASE_8_PLAN.md) - Detailed DoD per phase
- [QUICK_REFERENCE_Phase7_Phase8.md](QUICK_REFERENCE_Phase7_Phase8.md) - Patterns + troubleshooting
- [PERFORMANCE_GOVERNANCE.md](../PERFORMANCE_GOVERNANCE.md) - Core concepts

---

**Version**: 1.0
**Status**: Ready to implement
**Approval**: ✅ APPROVED
**Updated**: January 10, 2026

Start with **PR 1** immediately. Merge → **PR 2**. Total time: 7-10 hours.
