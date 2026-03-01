from __future__ import annotations

from tools import phase7_kpi_target_derivation


def test_derive_targets_tightens_phase6_baseline() -> None:
    phase6 = {
        "framework_version": "phase6_kpi_v1",
        "status": "baseline",
        "kpis": [
            {"name": "reliability_success_rate", "target": 0.98},
            {"name": "throughput_daily_verifies", "target": 20},
            {"name": "mttr_minutes", "target_max": 30},
            {"name": "gate_stability_pass_rate", "target": 0.97},
        ],
    }
    out = phase7_kpi_target_derivation.derive_targets(phase6)
    by_name = {k["name"]: k for k in out["kpis"]}

    assert out["framework_version"] == "phase7_kpi_v1"
    assert by_name["reliability_success_rate"]["target"] > 0.98
    assert by_name["throughput_daily_verifies"]["target"] > 20
    assert by_name["mttr_minutes"]["target_max"] < 30
    assert by_name["gate_stability_pass_rate"]["target"] > 0.97
