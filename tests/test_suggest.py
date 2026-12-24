# The language model and the category model are replaced, so the tests need no Ollama and no real data
import json

import httpx
import pytest
from fastapi.testclient import TestClient

import main
from city_reports.prompts import NEEDS_SIMILAR_REPORTS, PROMPTS
from city_reports.settings import FINAL_PROMPT
from city_reports.suggest import suggest

MESSAGE = "Auf dem Radweg am Musterplatz ist ein tiefes Loch. Kontakt: 0221 1234567"


class CategoryModel:
    def __init__(self, category="Defekte Oberfläche"):
        self.category = category
        self.texts = []

    def predict(self, texts):
        self.texts += texts
        return [self.category]


def make_client(seen: list, status=200, **answer) -> httpx.Client:
    form = {"place": "am Musterplatz", "danger": "no", "category": "Defekte Oberfläche", **answer}

    def reply(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content)["messages"][-1]["content"])
        return httpx.Response(status, json={"message": {"content": json.dumps(form)}})

    return httpx.Client(transport=httpx.MockTransport(reply))


def test_clear_report_has_nothing_to_check():
    result = suggest(MESSAGE, CategoryModel(), make_client([]), "")
    assert (result.category, result.place, result.danger) == ("Defekte Oberfläche", "am Musterplatz", "no")
    assert result.check == []


def test_both_methods_get_the_text_without_personal_data():
    model, seen = CategoryModel(), []
    suggest(MESSAGE, model, make_client(seen), "")
    assert "1234567" not in model.texts[0] and "[TELEFON]" in model.texts[0]
    assert "1234567" not in seen[0] and "[TELEFON]" in seen[0]


@pytest.mark.parametrize(
    "answer, reason",
    [
        ({"category": "Wilder Müll"}, "category not sure"),
        ({"danger": "yes"}, "possible danger"),
        ({"danger": "not clear"}, "danger not clear"),
        ({"place": "Erfundene Allee"}, "place not in text"),
    ],
)
def test_unclear_report_gets_a_reason(answer, reason):
    result = suggest(MESSAGE, CategoryModel(), make_client([], **answer), "")
    assert result.category == "Defekte Oberfläche"  # always from the simple method
    assert result.check == [reason]


def test_form_works_without_the_language_model():
    result = suggest(MESSAGE, CategoryModel(), make_client([], status=500), "")
    assert (result.category, result.place, result.danger) == ("Defekte Oberfläche", None, None)
    assert result.check == ["language model not available"]


def test_api_returns_the_suggestion(monkeypatch):
    monkeypatch.setattr(main, "FINAL_PROMPT", "examples")
    main.app.dependency_overrides = {
        main.get_category_model: CategoryModel,
        main.get_llm_client: lambda: make_client([]),
    }
    try:
        response = TestClient(main.app).post("/suggestions", json={"message": MESSAGE})
    finally:
        main.app.dependency_overrides = {}
    assert response.status_code == 200
    assert response.json() == {
        "category": "Defekte Oberfläche", "place": "am Musterplatz", "danger": "no", "check": []
    }


def test_missing_category_model_is_explained(monkeypatch, tmp_path):
    main.load_category_model.cache_clear()
    monkeypatch.setattr(main, "CATEGORY_MODEL_FILE", tmp_path / "missing.joblib")
    response = TestClient(main.app).post("/suggestions", json={"message": MESSAGE})
    assert response.status_code == 503
    assert "train_category_model" in response.json()["detail"]


# The app sends no similar reports, so it must not use a prompt that announces them
def test_final_prompt_fits_the_app():
    assert FINAL_PROMPT in PROMPTS
    assert FINAL_PROMPT not in NEEDS_SIMILAR_REPORTS
