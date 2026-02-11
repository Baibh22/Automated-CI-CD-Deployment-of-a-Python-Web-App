from fastapi.testclient import TestClient

from app.main import app


def test_root_returns_environment() -> None:
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["message"] == "fastapi-cicd-service"
    assert "environment" in payload
