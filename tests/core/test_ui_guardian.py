from __future__ import annotations

from src.utils.ui_guardian import UIGuardian


def test_validate_dashboard_state_handles_non_dict_input():
    g = UIGuardian()
    out = g.validate_dashboard_state("bad")  # type: ignore[arg-type]
    assert out["is_healthy"] is False
    assert out["status"] == "ERROR"


def test_validate_dashboard_state_normalizes_names_and_values():
    g = UIGuardian()
    status = {
        " workflow   trigger ": 1,
        "STATE inspector": True,
        "dependency visualizer": "yes",
        "memory mesh control": True,
    }
    out = g.validate_dashboard_state(status)
    assert out["is_healthy"] is True
    assert out["missing_components"] == []


def test_validate_dashboard_state_deduplicates_critical_components():
    g = UIGuardian()
    g.critical_components = ["Workflow Trigger", "workflow trigger", "State Inspector"]
    out = g.validate_dashboard_state({"workflow trigger": True})
    assert out["missing_components"] == ["state inspector"]
