import os
from unittest.mock import patch

import pytest

from src.config import ConfigError, load_settings


def test_prod_default_password_raises_error():
    """Test that loading settings in prod with default password raises ConfigError."""
    with patch.dict(
        os.environ,
        {
            "VO3LK3R_ENV": "prod",
            "VO3LK3R_DASHBOARD_PASSWORD": "admin",
            "VO3LK3R_AUTH_ENABLED": "true",
            "VO3LK3R_ADMIN_OVERRIDE_TOKEN": "test-admin-override",
            "VO3LK3R_QUANTUM_SECRET": "test-quantum-secret",
            "VO3LK3R_QUANTUM_SALT": "test-quantum-salt",
        },
    ):
        with pytest.raises(ConfigError) as excinfo:
            load_settings()
        assert "Default password 'admin' is not allowed in production" in str(excinfo.value)


def test_prod_custom_password_ok():
    """Test that loading settings in prod with custom password works."""
    with patch.dict(
        os.environ,
        {
            "VO3LK3R_ENV": "prod",
            "VO3LK3R_DASHBOARD_PASSWORD": "secure_password_123",
            "VO3LK3R_AUTH_ENABLED": "true",
            "VO3LK3R_ADMIN_OVERRIDE_TOKEN": "test-admin-override",
            "VO3LK3R_QUANTUM_SECRET": "test-quantum-secret",
            "VO3LK3R_QUANTUM_SALT": "test-quantum-salt",
        },
    ):
        settings = load_settings()
        assert settings.dashboard_password == "secure_password_123"


def test_dev_default_password_ok():
    """Test that loading settings in dev with default password is OK."""
    with patch.dict(
        os.environ, {"VO3LK3R_ENV": "dev", "VO3LK3R_DASHBOARD_PASSWORD": "admin", "VO3LK3R_AUTH_ENABLED": "true"}
    ):
        settings = load_settings()
        assert settings.dashboard_password == "admin"
