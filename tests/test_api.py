import pytest
from fastapi.testclient import TestClient

from app.main import app, reset_store


@pytest.fixture
def client():
    reset_store()
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_get_and_delete_note(client):
    created = client.post("/notes", json={"title": "Buy milk", "content": "2 litres"})
    assert created.status_code == 201
    note_id = created.json()["id"]

    fetched = client.get(f"/notes/{note_id}")
    assert fetched.status_code == 200
    assert fetched.json()["title"] == "Buy milk"

    assert client.get("/notes").json()[0]["id"] == note_id

    assert client.delete(f"/notes/{note_id}").status_code == 204
    assert client.get(f"/notes/{note_id}").status_code == 404


def test_create_note_rejects_empty_title(client):
    response = client.post("/notes", json={"title": ""})
    assert response.status_code == 422


def test_missing_note_returns_404(client):
    assert client.get("/notes/999").status_code == 404
    assert client.delete("/notes/999").status_code == 404


def test_simulated_failure_returns_500(client):
    assert client.get("/notes?fail=true").status_code == 500


def test_metrics_endpoint_counts_requests(client):
    client.get("/health")
    body = client.get("/metrics").text
    assert "http_requests_total" in body
    assert 'path="/health"' in body
    assert "http_request_duration_seconds_bucket" in body
