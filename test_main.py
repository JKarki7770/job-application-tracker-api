import pytest
from fastapi.testclient import TestClient

import database
from main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "test.db")

    with TestClient(app) as test_client:
        yield test_client


def test_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_application_rejects_duplicate(client):
    application = {
        "company": "Example Software",
        "job_id": "DEMO-001",
        "job_title": "Backend Engineer",
        "work_arrangement": "remote",
    }

    created = client.post("/applications", json=application)
    assert created.status_code == 201
    assert created.json()["status"] == "draft"

    application["company"] = "example software"
    duplicate = client.post("/applications", json=application)
    assert duplicate.status_code == 409


def test_list_applications_returns_saved_job(client):
    empty_response = client.get("/applications")
    assert empty_response.status_code == 200
    assert empty_response.json() == []

    created = client.post(
        "/applications",
        json={
            "company": "Example Software",
            "job_id": "LIST-001",
            "job_title": "Backend Engineer",
            "work_arrangement": "remote",
        },
    )
    assert created.status_code == 201

    response = client.get("/applications")
    assert response.status_code == 200
    assert response.json() == [created.json()]


def test_list_applications_filters_by_work_arrangement(client):
    application = {
        "company": "Example Software",
        "job_id": "FILTER-001",
        "job_title": "Backend Engineer",
        "work_arrangement": "remote",
    }

    remote = client.post("/applications", json=application)
    assert remote.status_code == 201

    hybrid = client.post(
        "/applications",
        json={**application, "job_id": "FILTER-002", "work_arrangement": "hybrid"},
    )
    assert hybrid.status_code == 201

    response = client.get("/applications", params={"work_arrangement": "remote"})
    assert response.status_code == 200
    assert response.json() == [remote.json()]
