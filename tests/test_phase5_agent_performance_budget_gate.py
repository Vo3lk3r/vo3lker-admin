from __future__ import annotations

import json
from pathlib import Path

from tools import phase5_agent_performance_budget_gate


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_budget_gate_pass_strict(tmp_path: Path) -> None:
    budgets = {
        "schema_version": "1.0",
        "profiles": {
            "phase5_default": {
                "required_agents": ["compliance", "content_build"],
                "agents": {
                    "compliance": {"max_duration_seconds": 10.0, "max_retries": 1},
                    "content_build": {"max_duration_seconds": 20.0, "max_retries": 1},
                },
            }
        },
    }
    metrics = {
        "agents": [
            {"agent": "compliance", "duration_seconds": 6.0, "retries_used": 0},
            {"agent": "content_build", "duration_seconds": 18.5, "retries_used": 1},
        ]
    }
    budgets_path = tmp_path / "budgets.json"
    metrics_path = tmp_path / "metrics.json"
    out_json = tmp_path / "result.json"
    out_md = tmp_path / "result.md"
    _write_json(budgets_path, budgets)
    _write_json(metrics_path, metrics)

    exit_code = phase5_agent_performance_budget_gate.main(
        [
            "--budgets",
            str(budgets_path),
            "--metrics",
            str(metrics_path),
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
            "--strict",
        ]
    )

    assert exit_code == 0
    result = _read_json(out_json)
    assert result["status"] == "PASS"
    assert result["violation_count"] == 0


def test_budget_gate_fail_strict_on_exceeded_budget(tmp_path: Path) -> None:
    budgets = {
        "schema_version": "1.0",
        "profiles": {
            "phase5_default": {
                "required_agents": ["compliance", "content_build"],
                "agents": {
                    "compliance": {"max_duration_seconds": 10.0, "max_retries": 1},
                    "content_build": {"max_duration_seconds": 20.0, "max_retries": 1},
                },
            }
        },
    }
    metrics = {
        "agents": [
            {"agent": "compliance", "duration_seconds": 11.0, "retries_used": 0},
        ]
    }
    budgets_path = tmp_path / "budgets.json"
    metrics_path = tmp_path / "metrics.json"
    out_json = tmp_path / "result_fail.json"
    out_md = tmp_path / "result_fail.md"
    _write_json(budgets_path, budgets)
    _write_json(metrics_path, metrics)

    exit_code = phase5_agent_performance_budget_gate.main(
        [
            "--budgets",
            str(budgets_path),
            "--metrics",
            str(metrics_path),
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
            "--strict",
        ]
    )

    assert exit_code == 10
    result = _read_json(out_json)
    assert result["status"] == "FAIL"
    assert result["violation_count"] >= 1
    assert "DURATION_BUDGET_EXCEEDED:compliance" in result["violations"]
    assert "REQUIRED_AGENT_MISSING:content_build" in result["violations"]


def test_budget_gate_fail_on_unknown_profile(tmp_path: Path) -> None:
    budgets = {
        "schema_version": "1.0",
        "profiles": {
            "phase5_default": {
                "required_agents": [],
                "agents": {},
            }
        },
    }
    metrics = {"agents": []}
    budgets_path = tmp_path / "budgets.json"
    metrics_path = tmp_path / "metrics.json"
    out_json = tmp_path / "result_unknown_profile.json"
    out_md = tmp_path / "result_unknown_profile.md"
    _write_json(budgets_path, budgets)
    _write_json(metrics_path, metrics)

    exit_code = phase5_agent_performance_budget_gate.main(
        [
            "--budgets",
            str(budgets_path),
            "--metrics",
            str(metrics_path),
            "--profile",
            "missing_profile",
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
            "--strict",
        ]
    )

    assert exit_code == 10
    result = _read_json(out_json)
    assert result["status"] == "FAIL"
    assert "UNKNOWN_PROFILE:missing_profile" in result["violations"]
