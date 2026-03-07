from __future__ import annotations

import json
import os
import shutil
import uuid
from pathlib import Path

from tools import phase16_cross_agent_slo_burnrate_tracking as tracking


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _snapshot(duration: float, retries: int, *, agent: str = "autopilot") -> dict:
    return {
        "checks": [
            {
                "agent": agent,
                "status": "pass",
                "duration_seconds": duration,
                "duration_budget_seconds": 45.0,
                "retries_used": retries,
                "retry_budget": 2,
            }
        ]
    }


def _policy() -> dict:
    return {
        "thresholds": {
            "duration_utilization_warn": 0.68,
            "duration_utilization_critical": 1.02,
            "retry_utilization_warn": 0.58,
            "retry_utilization_critical": 1.05,
            "burn_rate_warn": 0.68,
            "burn_rate_critical": 1.05,
        },
        "owners": {
            "autopilot": {
                "owner": "Ops Autopilot",
                "primary_channel": "ops-autopilot",
                "escalation_channel": "incident-sev1",
            }
        },
    }


def _new_test_root() -> Path:
    root = Path(".pytest_tmp_p1607_cases") / f"case_{uuid.uuid4().hex}"
    root.mkdir(parents=True, exist_ok=True)
    return root


def test_phase16_burnrate_pass() -> None:
    root = _new_test_root()
    try:
        snapshot = root / "s.json"
        trend = root / "t.json"
        policy = root / "p.json"
        out_json = root / "out.json"
        out_md = root / "out.md"
        _write(snapshot, _snapshot(30.0, 0))
        _write(trend, {"alerts": []})
        _write(policy, _policy())
        rc = tracking.main([
            "--snapshot-json", str(snapshot),
            "--trend-alert-json", str(trend),
            "--policy-json", str(policy),
            "--out-json", str(out_json),
            "--out-md", str(out_md),
            "--strict",
        ])
        assert rc == 0
        report = json.loads(out_json.read_text(encoding="utf-8"))
        assert report["status"] == "pass"
        assert report["agents"][0]["burn_level"] == "ok"
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_phase16_burnrate_warn_from_trend() -> None:
    root = _new_test_root()
    try:
        snapshot = root / "s.json"
        trend = root / "t.json"
        policy = root / "p.json"
        out_json = root / "out.json"
        out_md = root / "out.md"
        _write(snapshot, _snapshot(34.0, 0))
        _write(trend, {"alerts": [{"agent": "autopilot", "level": "warn"}]})
        _write(policy, _policy())
        rc = tracking.main([
            "--snapshot-json", str(snapshot),
            "--trend-alert-json", str(trend),
            "--policy-json", str(policy),
            "--out-json", str(out_json),
            "--out-md", str(out_md),
        ])
        assert rc == 0
        report = json.loads(out_json.read_text(encoding="utf-8"))
        assert report["status"] == "warn"
        assert report["agents"][0]["burn_level"] == "warn"
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_phase16_burnrate_strict_fail_on_missing_owner_mapping() -> None:
    root = _new_test_root()
    try:
        snapshot = root / "s.json"
        trend = root / "t.json"
        policy = root / "p.json"
        out_json = root / "out.json"
        out_md = root / "out.md"
        _write(snapshot, _snapshot(30.0, 0, agent="content_build"))
        _write(trend, {"alerts": []})
        _write(policy, _policy())
        rc = tracking.main([
            "--snapshot-json", str(snapshot),
            "--trend-alert-json", str(trend),
            "--policy-json", str(policy),
            "--out-json", str(out_json),
            "--out-md", str(out_md),
            "--strict",
        ])
        assert rc == 10
        report = json.loads(out_json.read_text(encoding="utf-8"))
        assert report["status"] == "fail"
        assert any(f["code"] == "missing_owner_mapping" for f in report["findings"])
    finally:
        shutil.rmtree(root, ignore_errors=True)

