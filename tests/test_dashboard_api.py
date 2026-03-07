import sys
from pathlib import Path

import pytest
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


def test_get_profile(client):
    response = client.get("/profile/")
    assert response.status_code == 200
    data = response.json()

    # Check top-level profile fields
    assert "username" in data
    assert "email" in data
    assert "role" in data
    assert "stats" in data

    # Check stats structure
    stats = data["stats"]
    assert "total_tasks" in stats
    assert "open_tasks" in stats
    assert "completed_tasks" in stats
    assert "active_agents" in stats

    # Values should be non-negative integers
    assert isinstance(stats["total_tasks"], int)
    assert isinstance(stats["open_tasks"], int)
    assert isinstance(stats["completed_tasks"], int)
    assert isinstance(stats["active_agents"], int)
    assert stats["total_tasks"] >= 0
    assert stats["open_tasks"] >= 0
    assert stats["completed_tasks"] >= 0
    assert stats["active_agents"] >= 0

