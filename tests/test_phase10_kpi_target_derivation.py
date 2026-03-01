from __future__ import annotations

from tools import phase10_kpi_target_derivation


def test_derive_targets_tightens_phase9_baseline() -> None:
    phase9 = {
        "framework_version": "phase9_kpi_v1",
        "status": "proposed",
        "kpis": [
            {"name": "reliability_success_rate", "target": 0.993},
            {"name": "throughput_daily_verifies", "target": 25},
            {"name": "mttr_minutes", "target_max": 22},
            {"name": "gate_stability_pass_rate", "target": 0.995},
        ],
    }
    out = phase10_kpi_target_derivation.derive_targets(phase9)
    by_name = {k["name"]: k for k in out["kpis"]}

    assert out["framework_version"] == "phase10_kpi_v1"
    assert by_name["reliability_success_rate"]["target"] > 0.993
    assert by_name["throughput_daily_verifies"]["target"] > 25
    assert by_name["mttr_minutes"]["target_max"] < 22
    assert by_name["gate_stability_pass_rate"]["target"] > 0.995
