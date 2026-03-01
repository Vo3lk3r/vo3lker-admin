from __future__ import annotations

from tools import phase15_kpi_target_derivation


def test_derive_targets_tightens_phase14_baseline() -> None:
    phase14 = {
        "framework_version": "phase14_kpi_v1",
        "status": "proposed",
        "kpis": [
            {"name": "reliability_success_rate", "target": 0.997},
            {"name": "throughput_daily_verifies", "target": 28},
            {"name": "mttr_minutes", "target_max": 18},
            {"name": "gate_stability_pass_rate", "target": 0.998},
        ],
    }
    out = phase15_kpi_target_derivation.derive_targets(phase14)
    by_name = {k["name"]: k for k in out["kpis"]}

    assert out["framework_version"] == "phase15_kpi_v1"
    assert by_name["reliability_success_rate"]["target"] > 0.997
    assert by_name["throughput_daily_verifies"]["target"] > 28
    assert by_name["mttr_minutes"]["target_max"] <= 18
    assert by_name["gate_stability_pass_rate"]["target"] >= 0.998


