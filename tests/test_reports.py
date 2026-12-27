# These tests need PostgreSQL with all migrations
import asyncio

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

import mcp_server
from city_reports.suggest import Suggestion
from database import engine
from main import app
from mcp import Client
from mcp.types import ElicitResult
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


def test_report_from_the_mcp_server_is_saved(monkeypatch):
    suggestion = Suggestion(category="Defekte Oberfläche", place=None, danger="yes", check=["no place found"])
    monkeypatch.setitem(mcp_server.waiting, "12345678", (REPORT["message"], suggestion))
    content = {"category": REPORT["category"], "place": REPORT["place"], "danger": REPORT["danger"], "save": True}

    async def confirm(context, question):
        return ElicitResult(action="accept", content=content)

    async def run():
        async with Client(mcp_server.server, elicitation_callback=confirm) as client:
            return await client.call_tool("save_report", {"form_id": "12345678"})

    text = asyncio.run(run()).content[0].text
    with Session(engine) as session:
        saved = session.get(Report, int(text.split()[3].rstrip(".")))
        assert {name: getattr(saved, name) for name in REPORT} == REPORT
        # Remove the test row again
        session.delete(saved)
        session.commit()
