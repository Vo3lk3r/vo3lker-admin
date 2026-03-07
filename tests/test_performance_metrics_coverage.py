"""Tests to increase coverage for src/performance_metrics.py."""
import json

import pytest

from src.performance_metrics import (
    GovernanceTriggers,
    PerformanceMetrics,
    PerformanceTracker,
    append_to_history,
    load_performance_history,
    write_performance_summary,
)


# ── PerformanceMetrics ────────────────────────────────────────────────────────

def test_metrics_derived_hashing_ratio():
    m = PerformanceMetrics(verify_total_seconds=10.0, hashing_seconds=2.0, files_hashed_count=100)
    assert m.hashing_ratio_percent == pytest.approx(20.0)
    assert m.files_per_second == pytest.approx(50.0)


def test_metrics_derived_zeros():
    m = PerformanceMetrics()
    assert m.hashing_ratio_percent == 0.0
    assert m.files_per_second == 0.0


def test_metrics_to_dict_round_trip():
    m = PerformanceMetrics(verify_total_seconds=5.0, hashing_seconds=1.0, files_hashed_count=10, cache_hit_rate=90.0)
    d = m.to_dict()
    assert d["verify_total_seconds"] == 5.0
    assert d["hashing_ratio_percent"] == pytest.approx(20.0)
    assert d["files_per_second"] == pytest.approx(10.0)


def test_metrics_from_dict():
    d = {"verify_total_seconds": 8.0, "hashing_seconds": 2.0, "files_hashed_count": 20, "cache_hit_rate": 75.0,
         "eval_seconds": 1.0, "tests_seconds": 3.0, "audit_seconds": 0.5,
         "evaluator_durations": {"step_accuracy": 0.1}}
    m = PerformanceMetrics.from_dict(d)
    assert m.verify_total_seconds == 8.0
    assert m.evaluator_durations == {"step_accuracy": 0.1}


def test_metrics_from_dict_defaults():
    m = PerformanceMetrics.from_dict({})
    assert m.verify_total_seconds == 0.0
    assert m.cache_hit_rate == 0.0


# ── GovernanceTriggers.check_triggers ─────────────────────────────────────────

def test_triggers_no_violations():
    t = GovernanceTriggers()
    m = PerformanceMetrics(verify_total_seconds=30.0, hashing_seconds=1.0, cache_hit_rate=95.0)
    result = t.check_triggers(m)
    assert result["optimize_now"] is False
    assert result["triggers_violated"] == []


def test_triggers_hashing_ratio_high():
    t = GovernanceTriggers(hashing_ratio_warning_percent=10.0)
    m = PerformanceMetrics(verify_total_seconds=10.0, hashing_seconds=5.0)
    result = t.check_triggers(m)
    assert "HASHING_RATIO_HIGH" in result["triggers_violated"]
    assert result["optimize_now"] is True


def test_triggers_cache_hit_rate_low():
    t = GovernanceTriggers(cache_hit_rate_warning_percent=80.0)
    m = PerformanceMetrics(cache_hit_rate=50.0)
    result = t.check_triggers(m)
    assert "CACHE_HIT_RATE_LOW" in result["triggers_violated"]


def test_triggers_cache_hit_rate_zero_ignored():
    """cache_hit_rate=0 means no data – should not trigger."""
    t = GovernanceTriggers(cache_hit_rate_warning_percent=80.0)
    m = PerformanceMetrics(cache_hit_rate=0.0)
    result = t.check_triggers(m)
    assert "CACHE_HIT_RATE_LOW" not in result["triggers_violated"]


def test_triggers_p95_regression():
    t = GovernanceTriggers(p95_regression_threshold_percent=50.0)
    m = PerformanceMetrics(verify_total_seconds=100.0)
    history = [30.0] * 7
    result = t.check_triggers(m, p95_history=history)
    assert "P95_REGRESSION" in result["triggers_violated"]


def test_triggers_p95_not_enough_history():
    t = GovernanceTriggers()
    m = PerformanceMetrics(verify_total_seconds=100.0)
    result = t.check_triggers(m, p95_history=[30.0] * 3)  # fewer than 7
    assert "P95_REGRESSION" not in result["triggers_violated"]


def test_triggers_from_budget_file(tmp_path):
    budget = {
        "governance_triggers": {
            "p95_regression_threshold_percent": 25.0,
            "hashing_ratio_warning_percent": 40.0,
            "cache_hit_rate_warning_percent": 85.0,
        }
    }
    p = tmp_path / "budgets.json"
    p.write_text(json.dumps(budget), encoding="utf-8")
    t = GovernanceTriggers.from_budget_file(p)
    assert t.p95_regression_threshold_percent == 25.0
    assert t.hashing_ratio_warning_percent == 40.0


def test_triggers_from_budget_file_missing_uses_defaults(tmp_path):
    t = GovernanceTriggers.from_budget_file(tmp_path / "missing.json")
    assert t.p95_regression_threshold_percent == 50.0


# ── PerformanceTracker ────────────────────────────────────────────────────────

def test_performance_tracker_measures_duration():
    with PerformanceTracker("test") as tracker:
        pass
    assert tracker.duration >= 0.0
    assert tracker.name == "test"


def test_performance_tracker_start_end_set():
    with PerformanceTracker("x") as t:
        assert t.start_time > 0
    assert t.end_time >= t.start_time


# ── write_performance_summary ─────────────────────────────────────────────────

def test_write_performance_summary_creates_file(tmp_path):
    m = PerformanceMetrics(verify_total_seconds=5.0)
    out = tmp_path / "output" / "perf.json"
    write_performance_summary(m, out)
    assert out.exists()
    data = json.loads(out.read_text())
    assert data["schema_version"] == "1.1"
    assert "metrics" in data


def test_write_performance_summary_with_triggers(tmp_path):
    m = PerformanceMetrics(verify_total_seconds=5.0, hashing_seconds=4.0)
    t = GovernanceTriggers(hashing_ratio_warning_percent=10.0)
    out = tmp_path / "perf.json"
    write_performance_summary(m, out, triggers=t)
    data = json.loads(out.read_text())
    assert "governance" in data


# ── load_performance_history ──────────────────────────────────────────────────

def test_load_performance_history_missing(tmp_path):
    result = load_performance_history(tmp_path / "missing.json")
    assert result == []


def test_load_performance_history_returns_last_n(tmp_path):
    p = tmp_path / "history.json"
    runs = [{"timestamp": f"2025-01-{i:02d}T00:00:00", "metrics": {}} for i in range(1, 11)]
    p.write_text(json.dumps({"runs": runs}), encoding="utf-8")
    result = load_performance_history(p, days=3)
    assert len(result) == 3


def test_load_performance_history_corrupt_file(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("not json", encoding="utf-8")
    result = load_performance_history(p)
    assert result == []


# ── append_to_history ─────────────────────────────────────────────────────────

def test_append_to_history_creates_file(tmp_path):
    p = tmp_path / "history.json"
    m = PerformanceMetrics(verify_total_seconds=10.0)
    append_to_history(p, m)
    assert p.exists()
    data = json.loads(p.read_text())
    assert len(data["runs"]) == 1


def test_append_to_history_appends_to_existing(tmp_path):
    p = tmp_path / "history.json"
    m = PerformanceMetrics(verify_total_seconds=10.0)
    append_to_history(p, m)
    append_to_history(p, m)
    data = json.loads(p.read_text())
    assert len(data["runs"]) == 2


def test_append_to_history_trims_to_30(tmp_path):
    p = tmp_path / "history.json"
    m = PerformanceMetrics()
    for _ in range(35):
        append_to_history(p, m)
    data = json.loads(p.read_text())
    assert len(data["runs"]) == 30


def test_append_to_history_with_corrupt_existing(tmp_path):
    p = tmp_path / "history.json"
    p.write_text("not valid json", encoding="utf-8")
    m = PerformanceMetrics(verify_total_seconds=5.0)
    append_to_history(p, m)
    data = json.loads(p.read_text())
    assert len(data["runs"]) == 1
