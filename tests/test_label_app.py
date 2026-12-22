# All reports here are invented
import json

import pytest
from fastapi.testclient import TestClient

from city_reports.label_app import create_app

REPORT = {
    "id": "1-2026",
    "reported_at": "2026-05-01T10:00:00+02:00",
    "text": "Die Laterne vor der Musterstraße 1 ist aus.",
    "category": "Straßenbeleuchtung",
    "city_category": "Leuchtmittel defekt",
    "address": "50667 Köln, Musterstraße 1",
}
LABEL = {"place": "Musterstraße 1", "danger": "no", "category": "Straßenbeleuchtung"}


@pytest.fixture
def client(tmp_path):
    (tmp_path / "test_reports.jsonl").write_text(json.dumps(REPORT) + "\n", encoding="utf-8")
    return TestClient(create_app(tmp_path))


def test_address_of_the_city_is_not_shown(client):
    data = client.get("/api/test").json()
    assert "address" not in data["reports"][0]
    assert data["labels"] == {}


def test_label_is_saved_and_loaded_again(client, tmp_path):
    assert client.put("/api/test/1-2026", json=LABEL).status_code == 200

    # A new app reads the same folder, like after a restart
    labels = TestClient(create_app(tmp_path)).get("/api/test").json()["labels"]
    assert labels["1-2026"]["place"] == "Musterstraße 1"
    assert labels["1-2026"]["category_changed"] is False


def test_empty_place_and_better_category_are_allowed(client):
    label = {"place": None, "danger": "not clear", "category": "Sonstiges"}
    saved = client.put("/api/test/1-2026", json=label).json()
    assert saved["place"] is None
    assert saved["category_changed"] is True


@pytest.mark.parametrize(
    "change",
    [{"place": "Andere Straße"}, {"place": ""}, {"danger": "maybe"}, {"category": "Unbekannt"}],
)
def test_wrong_input_is_rejected_and_not_saved(client, tmp_path, change):
    assert client.put("/api/test/1-2026", json=LABEL | change).status_code == 422
    assert not (tmp_path / "test_labels.json").exists()


def test_unknown_report_is_rejected(client):
    assert client.put("/api/test/9-2026", json=LABEL).status_code == 404
