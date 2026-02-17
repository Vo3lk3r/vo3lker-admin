from fastapi.testclient import TestClient

from dashboard.backend.main import app
from dashboard.backend.routers import auth

app.dependency_overrides[auth.get_current_username] = lambda: "test_user"

client = TestClient(app)


def test_api_metrics_plaintext():
    response = client.get("/api/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].split(";")[0] == "text/plain"
    assert "vo3lkr_up" in response.text
