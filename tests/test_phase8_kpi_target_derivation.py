from __future__ import annotations

from tools import phase8_kpi_target_derivation


def test_derive_targets_tightens_phase7_baseline() -> None:
    phase7 = {
        "framework_version": "phase7_kpi_v1",
        "status": "proposed",
        "kpis": [
            {"name": "reliability_success_rate", "target": 0.985},
            {"name": "throughput_daily_verifies", "target": 22},
            {"name": "mttr_minutes", "target_max": 27},
            {"name": "gate_stability_pass_rate", "target": 0.98},
        ],
    }
    out = phase8_kpi_target_derivation.derive_targets(phase7)
    by_name = {k["name"]: k for k in out["kpis"]}

    assert out["framework_version"] == "phase8_kpi_v1"
    assert by_name["reliability_success_rate"]["target"] > 0.985
    assert by_name["throughput_daily_verifies"]["target"] > 22
    assert by_name["mttr_minutes"]["target_max"] < 27
    assert by_name["gate_stability_pass_rate"]["target"] > 0.98
