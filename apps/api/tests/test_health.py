"""Tests for the GET /health endpoint."""
from fastapi.testclient import TestClient
from lumen_api.main import app


def test_health_returns_ok():
    """GET /health answers 200 with {"status": "ok"}, and needs no database (no engine fixture)."""
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
