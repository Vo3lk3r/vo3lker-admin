import os
import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Add project root to path
sys.path.append(str(Path(__file__).parents[2]))

from dashboard.backend.main import app


@pytest.fixture(scope="module")
def client():
    # Mock tracing setup to avoid OTLP errors
    # Set secure credentials for testing (via env or random)
    from unittest.mock import patch

    test_user = os.getenv("TEST_DASHBOARD_USER", f"test_user_{uuid.uuid4().hex[:8]}")
    test_pass = os.getenv("TEST_DASHBOARD_PASS", f"test_pass_{uuid.uuid4().hex[:8]}")

    # Mock settings.dashboard_user/password
    # Patch where it is USED (auth module) and where it is DEFINED (src.config)
    with (
        patch("dashboard.backend.routers.auth.settings") as mock_auth_settings,
        patch("src.config.settings") as mock_config_settings,
    ):
        # Configure auth settings
        mock_auth_settings.dashboard_user = test_user
        mock_auth_settings.dashboard_password = test_pass
        mock_auth_settings.dashboard_auth_enabled = True

        # Configure general settings
        mock_config_settings.repo_root = Path(__file__).parents[2]
        mock_config_settings.dashboard_user = test_user
        mock_config_settings.dashboard_password = test_pass

        with patch("dashboard.backend.main.setup_tracing"), TestClient(app) as c:
            # Add Basic Auth to all requests
            c.auth = (test_user, test_pass)
            yield c


def test_get_agents(client):
    response = client.get("/agents/")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0

    # Check for known agents from config
    agent_names = [a["name"].lower() for a in data]
    assert "legal_navigator" in agent_names
    assert "finance_controller" in agent_names

    # Check structure
    first_agent = data[0]
    assert "name" in first_agent
    assert "status" in first_agent
    assert "last_active" in first_agent
