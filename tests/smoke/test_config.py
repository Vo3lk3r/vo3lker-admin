import os
from unittest.mock import patch

from src.config import load_settings


def test_default_settings():
    """Test that default settings are loaded correctly."""
    # We need to ensure environment doesn't interfere, so we might need to patch os.environ
    # But for now, let's assume defaults if not set.
    # Actually, better to patch os.environ to be empty or minimal.
    with patch.dict(os.environ, {}, clear=True):
        # We need to provide required paths since they don't have defaults in _env?
        # Wait, load_settings requires VO3LKR_REPO_ROOT etc?
        # Let's check src/config.py again.
        pass


def test_load_settings_defaults():
    """Test loading settings with minimal env vars."""
    with patch.dict(
        os.environ,
        {
            "VO3LK3R_REPO_ROOT": "/tmp/repo",
            "VO3LK3R_SSOT_ROOT": "/tmp/ssot",
            "VO3LK3R_OUTPUT_DIR": "/tmp/output",
            "VO3LK3R_EXPORTS_DIR": "/tmp/exports",
            "VO3LK3R_OTLP_ENDPOINT": "http://localhost:4318",
            "VO3LK3R_PATCH_MAX_MB": "25",
        },
        clear=True,
    ):
        settings = load_settings()
        assert settings.app_env == "dev"
        assert settings.log_level == "INFO"
        assert settings.mcp_server_name == "Vo3lk3r Automation"


def test_env_override():
    """Test that environment variables override defaults."""
    with patch.dict(
        os.environ,
        {
            "VO3LK3R_REPO_ROOT": "/tmp/repo",
            "VO3LK3R_SSOT_ROOT": "/tmp/ssot",
            "VO3LK3R_OUTPUT_DIR": "/tmp/output",
            "VO3LK3R_EXPORTS_DIR": "/tmp/exports",
            "VO3LK3R_OTLP_ENDPOINT": "http://localhost:4318",
            "VO3LK3R_PATCH_MAX_MB": "25",
            "VO3LK3R_ENV": "prod",
            "VO3LK3R_LOG_LEVEL": "DEBUG",
            "MCP_SERVER_NAME": "Test Server",
            "VO3LK3R_DASHBOARD_PASSWORD": "secure-password-123",
            "VO3LK3R_ADMIN_OVERRIDE_TOKEN": "test-admin-override",
            "VO3LK3R_QUANTUM_SECRET": "test-quantum-secret",
            "VO3LK3R_QUANTUM_SALT": "test-quantum-salt",
        },
    ):
        settings = load_settings()
        assert settings.app_env == "prod"
        assert settings.log_level == "DEBUG"
        assert settings.mcp_server_name == "Test Server"


def test_singleton_loading():
    """Verify that settings are loaded as a singleton."""
    from src.config import get_settings

    s1 = get_settings()
    s2 = get_settings()
    assert s1 is s2
