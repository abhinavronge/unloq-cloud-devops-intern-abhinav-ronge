import pytest
from fastapi.testclient import TestClient

from shelf import config
from shelf.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path / "data"))
    return TestClient(app)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_list_is_empty_before_any_links(client):
    response = client.get("/api/links")
    assert response.status_code == 200
    assert response.json() == []


def test_add_then_list(client):
    created = client.post(
        "/api/links", json={"url": "https://example.com", "title": "Example"}
    )
    assert created.status_code == 201
    assert created.json()["title"] == "Example"

    links = client.get("/api/links").json()
    assert [link["url"] for link in links] == ["https://example.com"]


def test_title_defaults_to_url(client):
    created = client.post("/api/links", json={"url": "https://example.org"})
    assert created.json()["title"] == "https://example.org"


def test_rejects_non_http_urls(client):
    response = client.post("/api/links", json={"url": "javascript:alert(1)"})
    assert response.status_code == 422
