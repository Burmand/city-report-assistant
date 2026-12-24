import json

import httpx

from city_reports.llm import fill_form
from city_reports.similar_reports import SIMILAR_COUNT, SimilarReports, add_similar_reports

TRAIN = [{"text": f"Der Gully Nummer {number} ist verstopft", "category": "Gully verstopft"} for number in range(6)]
TRAIN.append({"text": "Die Laterne ist seit gestern dunkel", "category": "Straßenbeleuchtung"})


def test_most_similar_report_comes_first():
    found = SimilarReports(TRAIN).find("Eine Laterne ist dunkel")
    assert found[0]["category"] == "Straßenbeleuchtung"
    assert len(found) == SIMILAR_COUNT


def test_question_contains_similar_reports_and_the_new_one():
    question = add_similar_reports("Neue Meldung", [{"text": "Zeile 1\nZeile 2 " + "x" * 500, "category": "Graffiti"}])
    first, *_, last = question.splitlines()
    assert first == "Frühere Meldungen:"
    assert last == "Meldung: Neue Meldung"
    assert "- Zeile 1 Zeile 2 xxx" in question and "=> Graffiti" in question
    assert len(question) < 300


# A place from a similar report must never get into the form
def test_place_of_a_similar_report_is_removed():
    answer = {"place": "Beispielweg 3", "danger": "no", "category": "Graffiti"}
    client = httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"message": {"content": json.dumps(answer)}}))
    )
    form = fill_form(client, "", "Farbe an der Wand", [{"text": "Farbe am Beispielweg 3", "category": "Graffiti"}])
    assert form.place is None and form.problems == ["place not in text"]


def test_same_text_has_the_highest_similarity():
    same, new = SimilarReports(TRAIN).highest_similarity([TRAIN[0]["text"], "Katze"])
    assert round(same, 3) == 1
    assert new < 0.5
