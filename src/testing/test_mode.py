"""Helpers for detecting test and smoke modes without heavy imports."""

from __future__ import annotations

import os


def _truthy(value: str | None) -> bool:
    if not value:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


def is_smoke_mode() -> bool:
    """Return True when running smoke tests."""
    if _truthy(os.getenv("VO3LK3R_SMOKE_TEST")):
        return True
    current_test = os.getenv("PYTEST_CURRENT_TEST", "").lower()
    return "tests/smoke" in current_test or "test_smoke.py" in current_test


def is_test_mode() -> bool:
    """Return True for any test execution (smoke or full)."""
    if _truthy(os.getenv("VO3LK3R_TEST_MODE")):
        return True
    if is_smoke_mode():
        return True
    return bool(os.getenv("PYTEST_CURRENT_TEST"))


__all__ = ["is_smoke_mode", "is_test_mode"]
