# The online demo: same answers as Python, and no way to send or save a message
# The texts are invented, so the tests need no real data
import json
import random
import re
import shutil
from pathlib import Path

import pytest

from city_reports.demo_map import SQUARE, blur, find_area, find_width, is_inside, join_pieces, to_metres
from city_reports.demo_model import classify_in_node, make_small_model, save_small_model
from city_reports.fill_impressum import PLACEHOLDER, fill_impressum
from city_reports.simple_rules import find_danger, find_place
from city_reports.tfidf import build_model

DEMO = Path("demo")
TEXTS = [
    "Die Laterne in der Musterstraße ist dunkel", "Die Lampe am Musterplatz leuchtet nicht, alles dunkel",
    "Hier liegt seit Tagen Müll", "Ein altes Sofa und viel Müll liegen am Weg",
    "Ein tiefes Loch im Gehweg, Telefon 0221 1234567", "Der Gehweg hat ein Loch, Telefon 0221 1234567",
]
CATEGORIES = ["Licht", "Licht", "Müll", "Müll", "Weg", "Weg"]
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")


@pytest.fixture(scope="module")
def model():
    return build_model("letters", 0.1, "balanced").fit(TEXTS, CATEGORIES)


@needs_node
def test_browser_code_calculates_like_python(model, tmp_path):
    save_small_model(model, tmp_path / "model.json")
    # Without digits, because the public model does not know them
    texts = ["Die LATERNE ist dunkel!", "Müll, Müll und\nnoch mehr Müll", "ein Loch", "öäü ß 😀", "a", ""]
    answers = classify_in_node(tmp_path / "model.json", texts)
    for scores, answer in zip(model.predict_proba(texts), answers, strict=True):
        expected = dict(zip(model.classes_, scores, strict=True))
        assert {item["category"] for item in answer["results"]} == set(expected)
        for item in answer["results"]:
            assert item["score"] == pytest.approx(expected[item["category"]], abs=0.01)


@needs_node
def test_important_words_explain_the_answer(model, tmp_path):
    save_small_model(model, tmp_path / "model.json")
    [answer] = classify_in_node(tmp_path / "model.json", ["Hier liegt Müll."])
    assert answer["results"][0]["category"] == "Müll"
    assert "müll" in answer["importantWords"]


# The place and danger rules exist in Python and in JavaScript, so both must give the same answer
@needs_node
def test_browser_rules_work_like_python(model, tmp_path):
    save_small_model(model, tmp_path / "model.json")
    texts = [
        "In der Musterstraße 7 ist ein tiefes Loch.", "Beispieler Straße 12a, es besteht Gefahr", "Anna-Muster-Str. 5",
        "Am Übungsplatz liegt Müll", "Die Straße ist kaputt", "Im Park auf dem Gehweg", "MUSTERSTRASSE 3 und Beispielweg",
        "Die Löcher sind GEFÄHRLICH", "Schlagloch", "Am Straßenrand", "Musterstraßenbahn", "Das Moderloch stinkt", "",
        "Seit ungefähr drei Wochen", "Das ist ungefährlich", "Vom Musterufer bis zum Musterring 24",
        "Hauptstraße 5", "Hauptstraße", "Kalker Hauptstraße 55", "Bergisch Gladbacher Straße 102", "Hier Musterweg 5",
        "Keine Gefahr", "Ein Stromkabel hängt herunter", "Ein Baum ist umgefallen",
        "Ein Baum ist auf den Weg gefallen", "Das Bäumchen hat mir gefallen",
    ]
    for text, form in zip(texts, classify_in_node(tmp_path / "model.json", texts), strict=True):
        assert (form["place"], form["danger"]) == (find_place(text), find_danger(text)), text


def test_public_model_has_no_digits(model):
    assert any(re.search(r"\d", piece) for piece in model[0].get_feature_names_out())
    assert not any(re.search(r"\d", piece) for piece in make_small_model(model)["pieces"])


def test_published_model_has_only_short_parts_of_words():
    published = json.loads((DEMO / "model.json").read_text(encoding="utf-8"))
    assert set(published) == {"categories", "start_values", "weight_step", "pieces", "importance", "weights"}
    assert len(published["categories"]) == 17
    assert all(len(piece) <= 5 and not re.search(r"\d", piece) for piece in published["pieces"])


# The browser blocks every address that this rule does not allow
@pytest.mark.parametrize("name", ["index.html", "legal.html"])
def test_page_blocks_other_servers(name):
    html = (DEMO / name).read_text(encoding="utf-8")
    rule = re.search(r'Content-Security-Policy" content="([^"]+)"', html).group(1)
    assert "default-src 'none'" in rule and "form-action 'none'" in rule
    assert "http" not in rule and "*" not in rule and "unsafe" not in rule
    assert "<form" not in html


def test_code_never_sends_or_saves():
    code = "".join(file.read_text(encoding="utf-8") for file in DEMO.glob("*.js"))
    # The only requests load the three files of the demo
    assert re.findall(r"fetch\([^)]*\)", code) == ["fetch(file)"]
    assert re.findall(r"\bload\(([^)]*)\)", code) == ["file", '"model.json"', '"facts.json"', '"map.json"']
    for word in ["XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource", "localStorage", "sessionStorage",
                 "indexedDB", "cookie", "innerHTML", "location", "history", "console."]:
        assert word not in code


def test_demo_is_not_published_without_an_address():
    page = (DEMO / "legal.html").read_text(encoding="utf-8")
    # The repository only has the placeholder, never a real address
    assert PLACEHOLDER in page
    with pytest.raises(SystemExit):
        fill_impressum(page, "")
    filled = fill_impressum(page, "Erika Muster\nMusterweg 1\n12345 Musterstadt\nerika@example.com\n")
    assert "Erika Muster<br>Musterweg 1<br>12345 Musterstadt<br>erika@example.com" in filled
    assert PLACEHOLDER not in filled


def test_map_position_is_measured_from_the_middle():
    x, y = to_metres(6.96, 50.95)
    # Up is negative, like on a screen
    assert (round(x), round(y)) == (0, -1112)


def test_map_finds_the_district_and_the_river():
    long_shape = [(0, 0), (1000, 0), (1000, 100), (0, 100)]
    assert is_inside((500, 50), long_shape) and not is_inside((500, 150), long_shape)
    assert find_area(long_shape) == 100_000
    assert 80 < find_width(long_shape) < 100
    # Two halves of a river bank, the second one in the other direction
    assert join_pieces([[(0, 0), (1, 0), (1, 1)], [(0, 0), (0, 1), (1, 1)]])[0][0] in [(0, 0), (1, 1)]
    assert len(join_pieces([[(0, 0), (1, 0), (1, 1)], [(0, 0), (0, 1), (1, 1)]])) == 1


def test_map_hides_the_exact_place():
    choose = random.Random(3)
    places = {blur((1234, -567), choose) for _ in range(50)}
    assert len(places) == 50
    assert all(1200 <= x < 1200 + SQUARE and -600 <= y < -600 + SQUARE for x, y in places)


def test_published_map_has_only_numbers():
    city = json.loads((DEMO / "map.json").read_text(encoding="utf-8"))
    assert set(city) == {"size", "water", "islands", "districts", "labels", "categories", "dots"}
    assert all(isinstance(value, int) for places in city["dots"] for value in places)
    # The districts together have as many reports as the map has dots, for each category
    for index, places in enumerate(city["dots"]):
        assert len(places) / 2 == sum(counts[index] for *_, counts in city["districts"])
    # The page says that more than every fourth report is about illegal waste
    waste = city["dots"][city["categories"].index("Wilder Müll")]
    assert 0.25 < len(waste) / sum(map(len, city["dots"])) < 0.33


# The page must show the same numbers as the result files
def test_published_facts_fit_the_results():
    facts = json.loads((DEMO / "facts.json").read_text(encoding="utf-8"))
    simple = json.loads(Path("results/simple_methods.json").read_text(encoding="utf-8"))
    llm = json.loads(Path("results/llm_test_examples.json").read_text(encoding="utf-8"))
    assert facts["right"] == simple["all"]["tfidf"]["accuracy"]
    assert facts["comparison"]["tfidf"] == simple["sample"]["tfidf"]["accuracy"]
    assert facts["comparison"]["language_model"] == llm["category"]["accuracy"]
    for category in facts["categories"]:
        assert category["right"] == simple["all"]["tfidf"]["categories"][category["name"]]["recall"]
