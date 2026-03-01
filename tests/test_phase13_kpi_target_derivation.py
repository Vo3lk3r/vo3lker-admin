from __future__ import annotations

from tools import phase13_kpi_target_derivation


def test_derive_targets_tightens_phase12_baseline() -> None:
    phase12 = {
        "framework_version": "phase12_kpi_v1",
        "status": "proposed",
        "kpis": [
            {"name": "reliability_success_rate", "target": 0.996},
            {"name": "throughput_daily_verifies", "target": 27},
            {"name": "mttr_minutes", "target_max": 19},
            {"name": "gate_stability_pass_rate", "target": 0.998},
        ],
    }
    out = phase13_kpi_target_derivation.derive_targets(phase12)
    by_name = {k["name"]: k for k in out["kpis"]}

    assert out["framework_version"] == "phase13_kpi_v1"
    assert by_name["reliability_success_rate"]["target"] > 0.996
    assert by_name["throughput_daily_verifies"]["target"] > 27
    assert by_name["mttr_minutes"]["target_max"] <= 19
    assert by_name["gate_stability_pass_rate"]["target"] >= 0.998


