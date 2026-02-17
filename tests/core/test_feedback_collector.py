from __future__ import annotations

import json
from pathlib import Path

from src.optimization.feedback import FeedbackCollector


def test_collect_from_performance_history_basic(tmp_path: Path):
    history = {
        "runs": [
            {
                "timestamp": "2026-02-11T10:00:00",
                "metrics": {"p95": 1.2, "evaluator_durations": {"a": 0.5, "b": "1.7"}},
                "governance_violations": ["TOKEN_USAGE_HIGH"],
            }
        ]
    }
    history_path = tmp_path / "perf.json"
    history_path.write_text(json.dumps(history), encoding="utf-8")

    collector = FeedbackCollector(history_path=history_path, eval_results_path=tmp_path / "eval")
    entries = collector.collect_from_performance_history(days=7)

    assert len(entries) == 3
    global_entry = entries[0]
    assert global_entry.identifier == "global"
    assert global_entry.status == "warning"
    assert global_entry.observations == ["TOKEN_USAGE_HIGH"]
    assert entries[1].identifier == "evaluator:a"
    assert entries[1].metrics["duration_seconds"] == 0.5
    assert entries[2].metrics["duration_seconds"] == 1.7


def test_collect_from_performance_history_robust_to_bad_shapes(tmp_path: Path):
    history_path = tmp_path / "perf.json"
    history_path.write_text(
        json.dumps({"runs": [{"metrics": "bad", "governance_violations": "bad"}]}), encoding="utf-8"
    )
    collector = FeedbackCollector(history_path=history_path, eval_results_path=tmp_path / "eval")
    entries = collector.collect_from_performance_history(days=7)
    assert len(entries) == 1
    assert entries[0].status == "success"
    assert entries[0].metrics == {}
    assert isinstance(entries[0].timestamp, str) and entries[0].timestamp


def test_collect_from_evaluation_results_accepts_success_or_pass(tmp_path: Path):
    eval_dir = tmp_path / "eval"
    eval_dir.mkdir(parents=True, exist_ok=True)
    (eval_dir / "evaluation_summary.json").write_text(
        json.dumps({"status": "success", "metrics": {"score": 0.9}}), encoding="utf-8"
    )
    collector = FeedbackCollector(history_path=tmp_path / "missing.json", eval_results_path=eval_dir)
    entries = collector.collect_from_evaluation_results()
    assert len(entries) == 1
    assert entries[0].status == "success"
    assert entries[0].metrics["score"] == 0.9


def test_collect_all_produces_summary(tmp_path: Path):
    history_path = tmp_path / "perf.json"
    history_path.write_text(
        json.dumps(
            {
                "runs": [
                    {
                        "timestamp": "2026-02-11T10:00:00",
                        "metrics": {"evaluator_durations": {"a": 0.1}},
                        "governance_violations": [],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    eval_dir = tmp_path / "eval"
    eval_dir.mkdir(parents=True, exist_ok=True)
    (eval_dir / "evaluation_summary.json").write_text(json.dumps({"status": "fail", "metrics": {}}), encoding="utf-8")

    collector = FeedbackCollector(history_path=history_path, eval_results_path=eval_dir)
    agg = collector.collect_all()
    assert agg.summary["total_entries"] == len(agg.entries)
    assert agg.summary["by_source"]["performance_history"] == 2
    assert agg.summary["by_source"]["evaluation"] == 1
    assert agg.summary["by_status"]["failure"] == 1
