# The app uses the real code and models of the demo. They are in the repository, so the tests need no other data
import shutil

import pytest
from fastapi.testclient import TestClient

import main
from city_reports import suggest as suggest_module
from city_reports.categories import MERGED_CATEGORIES
from city_reports.suggest import suggest

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")


def test_clear_report_has_nothing_to_check():
    result = suggest("Wilder Müll in der Musterstraße 7, seit Tagen liegen hier Müllsäcke und ein altes Sofa.")
    assert (result.category, result.place, result.danger) == ("Wilder Müll", "Musterstraße 7", "no")
    assert result.check == []


@pytest.mark.parametrize(
    "message, reason",
    [
        ("Auf dem Radweg am Musterplatz ist ein tiefes Loch.", "possible danger"),
        ("Hier liegen seit Tagen Müllsäcke und ein altes Sofa.", "no place found"),
        ("Im Musterweg 7 ist der Pfosten umgeknickt.", "category not sure"),
        ("Mein Nachbar in der Musterstraße 7 hört jede Nacht laute Musik.", "no fitting category found"),
    ],
)
def test_unclear_report_gets_a_reason(message, reason):
    result = suggest(message)
    assert reason in result.check
    # The form always gets one of the 17 categories, because the city needs one
    assert result.category in MERGED_CATEGORIES


# The demo only says yes or no. The app has a third answer for the cases in between
@pytest.mark.parametrize("score, danger", [(0.14, "no"), (0.15, "not clear")])
def test_danger_can_be_not_clear(monkeypatch, score, danger):
    answer = {"results": [{"category": "Wilder Müll", "score": 0.9}], "place": "Musterweg", "placeHasName": True, "danger": "no", "dangerScore": score}
    monkeypatch.setattr(suggest_module, "classify_in_node", lambda texts: [answer])
    result = suggest("Müll im Musterweg")
    assert result.danger == danger
    assert result.check == (["danger not clear"] if danger == "not clear" else [])


def test_models_get_the_text_without_personal_data(monkeypatch):
    seen = []
    answer = {"results": [{"category": "Wilder Müll", "score": 0.9}], "place": "Musterweg", "placeHasName": True, "danger": "no", "dangerScore": 0.1}
    monkeypatch.setattr(suggest_module, "classify_in_node", lambda texts: seen.extend(texts) or [answer])
    suggest("Müll im Musterweg, Kontakt: 0221 1234567")
    assert "1234567" not in seen[0] and "[TELEFON]" in seen[0]


def test_api_returns_the_suggestion():
    response = TestClient(main.app).post("/suggestions", json={"message": "In der Musterstraße 7 ist ein tiefes Schlagloch."})
    assert response.status_code == 200
    assert response.json() == {
        "category": "Defekte Oberfläche", "place": "Musterstraße 7", "danger": "yes", "check": ["possible danger"]
    }


def test_missing_node_is_explained(monkeypatch):
    def fail(message):
        raise FileNotFoundError("node")

    monkeypatch.setattr(main, "suggest", fail)
    response = TestClient(main.app).post("/suggestions", json={"message": "Müll im Musterweg"})
    assert response.status_code == 503
    assert "Node.js" in response.json()["detail"]
