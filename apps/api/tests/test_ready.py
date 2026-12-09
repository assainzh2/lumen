"""Tests for the GET /ready endpoint."""
from fastapi.testclient import TestClient
from lumen_api.main import app
from lumen_api.db import get_engine
import sqlalchemy as sa

def test_ready_returns_ok(engine: sa.Engine) -> None:
    """GET /ready answers 200 with {"status": "ready"}, and needs a database (engine fixture)."""
    app.dependency_overrides[get_engine] = lambda: engine
    client = TestClient(app)
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
    app.dependency_overrides.clear()  # clean up after ourselves
    