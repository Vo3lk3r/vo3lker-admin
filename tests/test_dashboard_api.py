import sys
from pathlib import Path

import pytest

pytest.importorskip("fastapi", reason="fastapi not installed; skipping dashboard API tests")

from fastapi.testclient import TestClient

# Add project root to path
sys.path.append(str(Path(__file__).parents[1]))

from dashboard.backend.main import app


@pytest.fixture(scope="module")
def client():
    # Mock tracing setup to avoid OTLP errors
    from unittest.mock import patch

    with patch("dashboard.backend.main.setup_tracing"), TestClient(app) as c:
        yield c


def test_get_agents(client):
    response = client.get("/agents/")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0

    # Check for known agents from config
    agent_names = [a["name"] for a in data]
    assert "LEGAL_NAVIGATOR" in agent_names
    assert "FINANCE_CONTROLLER" in agent_names

    # Check structure
    first_agent = data[0]
    assert "name" in first_agent
    assert "status" in first_agent
    assert "last_active" in first_agent
