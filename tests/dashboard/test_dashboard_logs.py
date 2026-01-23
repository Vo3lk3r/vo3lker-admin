import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Add project root to path
sys.path.append(str(Path(__file__).parents[2]))

from dashboard.backend.main import app


@pytest.fixture(scope="module")
def client():
    # Mock tracing setup to avoid OTLP errors
    from unittest.mock import patch

    with patch("dashboard.backend.main.setup_tracing"), TestClient(app) as c:
        # Auth disabled by default for tests unless mocked otherwise,
        # but app might have it enabled via config.
        # We should set auth just in case.
        c.auth = ("admin", "admin")
        yield c


def test_get_system_logs(client):
    response = client.get("/system/logs")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    # assert len(data) == 10  # We generate 10 logs (Removed strict check as other tests pollute logs)
    assert len(data) >= 10

    # Verify log format
    first_log = data[0]
    assert isinstance(first_log, str)
    assert first_log.startswith("[")  # Should start with timestamp
    assert "] [" in first_log  # Should contain level separator
