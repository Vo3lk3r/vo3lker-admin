from __future__ import annotations

from tools import phase11_kpi_target_derivation


def test_derive_targets_tightens_phase10_baseline() -> None:
    phase10 = {
        "framework_version": "phase10_kpi_v1",
        "status": "proposed",
        "kpis": [
            {"name": "reliability_success_rate", "target": 0.995},
            {"name": "throughput_daily_verifies", "target": 26},
            {"name": "mttr_minutes", "target_max": 20},
            {"name": "gate_stability_pass_rate", "target": 0.998},
        ],
    }
    out = phase11_kpi_target_derivation.derive_targets(phase10)
    by_name = {k["name"]: k for k in out["kpis"]}

    assert out["framework_version"] == "phase11_kpi_v1"
    assert by_name["reliability_success_rate"]["target"] > 0.995
    assert by_name["throughput_daily_verifies"]["target"] > 26
    assert by_name["mttr_minutes"]["target_max"] <= 20
    assert by_name["gate_stability_pass_rate"]["target"] >= 0.998
