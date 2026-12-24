# These tests need PostgreSQL with all migrations
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from database import engine
from main import app
from models import Report

client = TestClient(app)
REPORT = {
    "message": "Auf dem Radweg am Musterplatz ist ein tiefes Loch.",
    "category": "Defekte Oberfläche",
    "place": "am Musterplatz",
    "danger": "yes",
    "checked_by_person": True,
}


def test_confirmed_report_is_saved():
    response = client.post("/reports", json=REPORT)
    assert response.status_code == 201

    with Session(engine) as session:
        saved = session.get(Report, response.json()["id"])
        assert saved is not None
        assert {name: getattr(saved, name) for name in REPORT} == REPORT
        assert saved.reported_at is not None
        # Remove the test row again
        session.delete(saved)
        session.commit()


def test_wrong_report_is_not_saved():
    assert client.post("/reports", json={**REPORT, "category": "Raumschiffe"}).status_code == 422
