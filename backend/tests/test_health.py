from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


def test_health_ok_when_database_connected() -> None:
    with patch("app.api.health.check_database_connection", return_value=True):
        client = TestClient(app)
        response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "connected"
    assert payload["timestamp"].endswith("+00:00") or payload["timestamp"].endswith("Z")


def test_health_degraded_when_database_disconnected() -> None:
    with patch("app.api.health.check_database_connection", return_value=False):
        # Avoid lifespan startup DB noise affecting assertions
        with patch("app.core.lifespan.check_database_connection", return_value=False):
            client = TestClient(app)
            response = client.get("/health")

    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["database"] == "disconnected"
