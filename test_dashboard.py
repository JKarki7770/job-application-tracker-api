from io import BytesIO

from fastapi.testclient import TestClient
from openpyxl import load_workbook

import database
from main import app


def test_export_and_history_support_existing_api(tmp_path, monkeypatch):
    monkeypatch.delenv("TRACKER_DEMO", raising=False)
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "test.db")
    with TestClient(app) as client:
        created = client.post("/applications", json={
            "company": "Sample Company",
            "job_title": "=1+1",
            "job_id": "00017",
            "work_arrangement": "remote",
        })
        assert created.status_code == 201
        application_id = created.json()["id"]
        url = f"/applications/{application_id}/status"

        assert client.patch(url, json={"status": "interview"}).status_code == 409
        assert client.patch(url, json={
            "status": "submitted", "confirmation_date": "2026-11-29",
        }).status_code == 200
        for status in ("interview", "offered", "accepted"):
            assert client.patch(url, json={"status": status}).status_code == 200

        response = client.get("/applications/export.xlsx")
        assert response.status_code == 200
        assert "job-applications.xlsx" in response.headers["content-disposition"]
        workbook = load_workbook(BytesIO(response.content))
        assert workbook["Applications"]["D2"].value == "00017"
        assert workbook["Applications"]["C2"].data_type == "s"
        assert workbook["Applications"]["C2"].value == "=1+1"
        assert workbook["Applications"]["G2"].value.date().isoformat() == "2026-11-29"
        assert workbook["Status history"].max_row == 5

        data = client.get("/dashboard/data").json()
        assert data["counts"] == {"tracked": 1, "submitted": 1, "interviews": 1, "offers": 1}
        assert data["flows"] == [
            {"source": "submitted", "target": "interview", "count": 1},
            {"source": "interview", "target": "offered", "count": 1},
            {"source": "offered", "target": "accepted", "count": 1},
        ]


def test_public_demo_has_its_own_read_only_data(tmp_path, monkeypatch):
    monkeypatch.setenv("TRACKER_DEMO", "1")
    personal_path = tmp_path / "personal.db"
    monkeypatch.setattr(database, "DATABASE_PATH", personal_path)
    with TestClient(app) as client:
        assert client.get("/").status_code == 200
        data = client.get("/dashboard/data").json()
        assert data["demo"] and data["counts"]["tracked"] == 9
        assert client.post("/applications", json={}).status_code == 403
        assert client.patch("/applications/1/status", json={}).status_code == 403
        assert client.get("/applications/export.xlsx").status_code == 200
        assert not personal_path.exists()
    assert database.DATABASE_PATH == personal_path
