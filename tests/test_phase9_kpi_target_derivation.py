from __future__ import annotations

from tools import phase9_kpi_target_derivation


def test_derive_targets_tightens_phase8_baseline() -> None:
    phase8 = {
        "framework_version": "phase8_kpi_v1",
        "status": "proposed",
        "kpis": [
            {"name": "reliability_success_rate", "target": 0.99},
            {"name": "throughput_daily_verifies", "target": 24},
            {"name": "mttr_minutes", "target_max": 24},
            {"name": "gate_stability_pass_rate", "target": 0.99},
        ],
    }
    out = phase9_kpi_target_derivation.derive_targets(phase8)
    by_name = {k["name"]: k for k in out["kpis"]}

    assert out["framework_version"] == "phase9_kpi_v1"
    assert by_name["reliability_success_rate"]["target"] > 0.99
    assert by_name["throughput_daily_verifies"]["target"] > 24
    assert by_name["mttr_minutes"]["target_max"] < 24
    assert by_name["gate_stability_pass_rate"]["target"] > 0.99
