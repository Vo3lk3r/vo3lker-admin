from __future__ import annotations

import json
from pathlib import Path

from tools import phase13_cross_agent_slo_burnrate_tracking as tracking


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
            "duration_utilization_warn": 0.85,
            "duration_utilization_critical": 1.05,
            "retry_utilization_warn": 0.75,
            "retry_utilization_critical": 1.1,
            "burn_rate_warn": 0.85,
            "burn_rate_critical": 1.1,
        },
        "owners": {
            "autopilot": {
                "owner": "Ops Autopilot",
                "primary_channel": "ops-autopilot",
                "escalation_channel": "incident-sev1",
            }
        },
    }


def test_phase13_burnrate_pass(tmp_path: Path) -> None:
    s = tmp_path / "s.json"
    t = tmp_path / "t.json"
    p = tmp_path / "p.json"
    o = tmp_path / "o.json"
    m = tmp_path / "o.md"
    _write(s, _snapshot(30.0, 0))
    _write(t, {"alerts": []})
    _write(p, _policy())
    rc = tracking.main(
        [
            "--snapshot-json",
            str(s),
            "--trend-alert-json",
            str(t),
            "--policy-json",
            str(p),
            "--out-json",
            str(o),
            "--out-md",
            str(m),
            "--strict",
        ]
    )
    assert rc == 0
    report = json.loads(o.read_text(encoding="utf-8"))
    assert report["status"] == "pass"
    assert report["agents"][0]["burn_level"] == "ok"


def test_phase13_burnrate_warn_from_trend(tmp_path: Path) -> None:
    s = tmp_path / "s.json"
    t = tmp_path / "t.json"
    p = tmp_path / "p.json"
    o = tmp_path / "o.json"
    m = tmp_path / "o.md"
    _write(s, _snapshot(34.0, 0))
    _write(t, {"alerts": [{"agent": "autopilot", "level": "warn"}]})
    _write(p, _policy())
    rc = tracking.main(
        [
            "--snapshot-json",
            str(s),
            "--trend-alert-json",
            str(t),
            "--policy-json",
            str(p),
            "--out-json",
            str(o),
            "--out-md",
            str(m),
        ]
    )
    assert rc == 0
    report = json.loads(o.read_text(encoding="utf-8"))
    assert report["status"] == "warn"
    assert report["agents"][0]["burn_level"] == "warn"


def test_phase13_burnrate_strict_fail_on_missing_owner_mapping(tmp_path: Path) -> None:
    s = tmp_path / "s.json"
    t = tmp_path / "t.json"
    p = tmp_path / "p.json"
    o = tmp_path / "o.json"
    m = tmp_path / "o.md"
    _write(s, _snapshot(30.0, 0, agent="content_build"))
    _write(t, {"alerts": []})
    _write(p, _policy())
    rc = tracking.main(
        [
            "--snapshot-json",
            str(s),
            "--trend-alert-json",
            str(t),
            "--policy-json",
            str(p),
            "--out-json",
            str(o),
            "--out-md",
            str(m),
            "--strict",
        ]
    )
    assert rc == 10
    report = json.loads(o.read_text(encoding="utf-8"))
    assert report["status"] == "fail"
    assert any(f["code"] == "missing_owner_mapping" for f in report["findings"])





