from __future__ import annotations

from src.security.sovereignty_auditor import SensitivityLevel, SovereigntyAuditor


def test_validate_step_normalizes_provider_case():
    auditor = SovereigntyAuditor(strict_mode=True)
    assert auditor.validate_step("a1", "OPENAI", SensitivityLevel.INTERNAL) is True


def test_audit_workflow_handles_invalid_shapes_and_unknown_sensitivity():
    auditor = SovereigntyAuditor(strict_mode=True)
    workflow = {
        "steps": [
            "bad-step",
            {"id": "s1", "provider": "openai", "sensitivity": "UNKNOWN_LEVEL"},
            {"provider": "openai", "sensitivity": "INTERNAL"},
            {"id": "s3", "provider": "openai", "sensitivity": "RESTRICTED"},
        ]
    }
    violations = auditor.audit_workflow(workflow)
    assert {"step_id": "s3", "violation": "Provider 'openai' not allowed for RESTRICTED"} in violations
    assert any(v["step_id"] == "unknown_step" for v in violations) is False


def test_audit_workflow_non_dict_input_returns_empty():
    auditor = SovereigntyAuditor(strict_mode=True)
    assert auditor.audit_workflow("bad") == []  # type: ignore[arg-type]
