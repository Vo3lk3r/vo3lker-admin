from __future__ import annotations

import pytest

from src.utils.dependency_manager import DependencyError, check_dependencies, validate_agent_dependencies


def test_check_dependencies_accepts_valid_builtin_modules():
    assert check_dependencies(["json", "math"]) is True


def test_check_dependencies_rejects_invalid_payload_types():
    assert check_dependencies("json") is True
    with pytest.raises(DependencyError):
        check_dependencies([""], symbols=["badformat", "os:"])


def test_check_dependencies_reports_missing_symbol():
    with pytest.raises(DependencyError):
        check_dependencies(["json"], symbols=["json:not_there"])


def test_validate_agent_dependencies_handles_non_dict_requirements():
    assert validate_agent_dependencies("AgentX", requirements=None) is False
