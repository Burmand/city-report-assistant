# These tests use a fake model server, so they need no Ollama. All reports are invented
import json

import httpx
import pytest

from city_reports.categories import MERGED_CATEGORIES
from city_reports.llm import ANSWER_SCHEMA, read_answer
from city_reports.prompts import PROMPTS
from city_reports.run_llm import load_finished, run
from city_reports.score_llm import score_run

TEXT = "Loch im Weg an der Musterstraße 5,\nbitte prüfen."
REPORTS = [{"id": str(number), "text": TEXT, "category": "Defekte Oberfläche"} for number in range(3)]


def make_answer(place="Musterstraße 5", danger="yes", category="Defekte Oberfläche") -> str:
    return json.dumps({"place": place, "danger": danger, "category": category})


def make_client(calls: list, fail_at: int | None = None) -> httpx.Client:
    def handler(request):
        calls.append(json.loads(request.content))
        if len(calls) == fail_at:
            return httpx.Response(500)
        return httpx.Response(200, json={"message": {"content": make_answer()}})

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_good_answer_is_used():
    form = read_answer(make_answer(), TEXT)
    assert (form.place, form.danger, form.category) == ("Musterstraße 5", "yes", "Defekte Oberfläche")
    assert form.problems == []


def test_invented_place_is_removed():
    form = read_answer(make_answer(place="Andere Straße 9"), TEXT)
    assert form.place is None
    assert form.problems == ["place not in text"]


def test_place_over_a_line_break_is_accepted():
    assert read_answer(make_answer(place="musterstraße 5, bitte"), TEXT).place is not None


@pytest.mark.parametrize("answer", ["", '{"place": "Muster', make_answer(category="Neu"), make_answer(danger="maybe")])
def test_invalid_answer_leaves_the_form_empty(answer):
    form = read_answer(answer, TEXT)
    assert (form.place, form.danger, form.category) == (None, None, None)
    assert form.problems == ["invalid answer"]


def test_schema_contains_exactly_our_categories():
    assert ANSWER_SCHEMA["properties"]["category"]["enum"] == list(MERGED_CATEGORIES)


# The model does not see the schema as text, so each prompt must name the categories
@pytest.mark.parametrize("instructions", PROMPTS.values(), ids=PROMPTS.keys())
def test_every_prompt_names_all_categories(instructions):
    assert [category for category in MERGED_CATEGORIES if category not in instructions] == []


def test_stopped_run_continues_without_asking_again(tmp_path):
    path = tmp_path / "answers.jsonl"
    # Call 1 loads the model, call 2 answers report 0, call 3 fails
    with pytest.raises(httpx.HTTPStatusError):
        run(make_client([], fail_at=3), REPORTS, "Regeln", path)
    assert [answer["id"] for answer in load_finished(path)] == ["0"]

    calls = []
    answers = run(make_client(calls), REPORTS, "Regeln", path)
    assert [answer["id"] for answer in answers] == ["0", "1", "2"]
    # One call to load the model and one for each open report
    assert len(calls) == 3


def test_finished_run_does_not_call_the_model(tmp_path):
    path = tmp_path / "answers.jsonl"
    run(make_client([]), REPORTS, "Regeln", path)
    calls = []
    run(make_client(calls), REPORTS, "Regeln", path)
    assert calls == []


def test_half_written_line_is_asked_again(tmp_path):
    path = tmp_path / "answers.jsonl"
    path.write_text('{"id": "0"}\n{"id": "1", "sec', encoding="utf-8")
    assert load_finished(path) == [{"id": "0"}]
    run(make_client([]), REPORTS, "Regeln", path)
    assert [answer["id"] for answer in load_finished(path)] == ["0", "1", "2"]


# Scoring must never change the file of a run that is still writing
def test_reading_does_not_change_the_file(tmp_path):
    path = tmp_path / "answers.jsonl"
    path.write_text('{"id": "0"}\n{"id": "1", "sec', encoding="utf-8")
    load_finished(path)
    assert path.read_text(encoding="utf-8") == '{"id": "0"}\n{"id": "1", "sec'


def test_broken_line_in_the_middle_is_an_error(tmp_path):
    path = tmp_path / "answers.jsonl"
    path.write_text('{"id": "0"}\n{"id": \n{"id": "2"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="Line 2"):
        load_finished(path)


def test_unfinished_run_is_not_scored():
    with pytest.raises(ValueError):
        score_run(REPORTS, {}, [])
