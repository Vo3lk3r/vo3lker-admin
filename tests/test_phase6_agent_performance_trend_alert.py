from __future__ import annotations

import json
from pathlib import Path

from tools import phase6_agent_performance_trend_alert


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _mk_snapshot(*, duration: float, budget: float, retries: int, retry_budget: int) -> dict:
    return {
        "generated_at_utc": "2026-03-01T00:00:00Z",
        "profile": "phase5_default",
        "status": "PASS",
        "violation_count": 0,
        "checks": [
            {
                "agent": "autopilot",
                "status": "pass",
                "duration_seconds": duration,
                "duration_budget_seconds": budget,
                "retries_used": retries,
                "retry_budget": retry_budget,
            }
        ],
    }


def test_trend_alert_warn_and_history_append(tmp_path: Path) -> None:
    snapshot = tmp_path / "snapshot.json"
    thresholds = tmp_path / "thresholds.json"
    history = tmp_path / "trend.jsonl"
    out_json = tmp_path / "alert.json"
    out_md = tmp_path / "alert.md"

    _write(snapshot, _mk_snapshot(duration=41.0, budget=45.0, retries=1, retry_budget=2))
    _write(
        thresholds,
        {
            "schema_version": "1.0",
            "min_history_points_for_alert": 1,
            "thresholds": {
                "duration_utilization_warn": 0.9,
                "duration_utilization_critical": 1.0,
                "retry_utilization_warn": 0.8,
                "retry_utilization_critical": 1.0,
            },
        },
    )

    code = phase6_agent_performance_trend_alert.main(
        [
            "--snapshot-json",
            str(snapshot),
            "--thresholds",
            str(thresholds),
            "--history-jsonl",
            str(history),
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
        ]
    )
    assert code == 0
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["status"] == "warn"
    assert report["warn_count"] >= 1
    assert history.exists()
    assert len(history.read_text(encoding="utf-8").splitlines()) == 1


def test_trend_alert_strict_fails_on_critical(tmp_path: Path) -> None:
    snapshot = tmp_path / "snapshot.json"
    thresholds = tmp_path / "thresholds.json"
    history = tmp_path / "trend.jsonl"
    out_json = tmp_path / "alert.json"
    out_md = tmp_path / "alert.md"

    _write(snapshot, _mk_snapshot(duration=50.0, budget=45.0, retries=3, retry_budget=2))
    _write(
        thresholds,
        {
            "schema_version": "1.0",
            "min_history_points_for_alert": 1,
            "thresholds": {
                "duration_utilization_warn": 0.9,
                "duration_utilization_critical": 1.0,
                "retry_utilization_warn": 0.8,
                "retry_utilization_critical": 1.0,
            },
        },
    )

    code = phase6_agent_performance_trend_alert.main(
        [
            "--snapshot-json",
            str(snapshot),
            "--thresholds",
            str(thresholds),
            "--history-jsonl",
            str(history),
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
            "--strict",
        ]
    )
    assert code == 10
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["critical_count"] >= 1
    assert report["status"] == "fail"
