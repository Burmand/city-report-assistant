# The online demo: same answers as Python, and no way to send or save a message
# The texts are invented, so the tests need no real data
import json
import random
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from city_reports.browser_code import NO_TOPIC, classify_in_node
from city_reports.demo_map import SQUARE, blur, find_area, find_width, is_inside, join_pieces, to_metres
from city_reports.demo_model import make_small_model, save_small_model, train_model
from city_reports.files import read_json
from city_reports.fill_impressum import PLACEHOLDER, fill_impressum
from city_reports.measure_demo import score_messages
from city_reports.measure_visitors import RESULT_FILE, measure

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
    return train_model(TEXTS, CATEGORIES, [1.0] * len(TEXTS), min_texts=2)


@needs_node
def test_browser_code_calculates_like_python(model, tmp_path):
    save_small_model(model, tmp_path / "model.json")
    # Without digits, because the public model does not know them
    texts = ["Die LATERNE ist dunkel!", "Müll, Müll und\nnoch mehr Müll", "ein Loch", "öäü ß 😀", "a", ""]
    answers = classify_in_node(texts, tmp_path / "model.json")
    for scores, answer in zip(model.predict_proba(texts), answers, strict=True):
        expected = dict(zip(model.classes_, scores, strict=True))
        assert {item["category"] for item in answer["results"]} == set(expected)
        for item in answer["results"]:
            assert item["score"] == pytest.approx(expected[item["category"]], abs=0.01)


@needs_node
def test_important_words_explain_the_answer(model, tmp_path):
    save_small_model(model, tmp_path / "model.json")
    [answer] = classify_in_node(["Hier liegt Müll."], tmp_path / "model.json")
    assert answer["results"][0]["category"] == "Müll"
    assert "Müll" in [word["text"] for word in answer["importantWords"]]


# The place is always copied from the text. None means that the text names no place
PLACES = {
    "In der Musterstraße 7 ist ein tiefes Loch.": "Musterstraße 7",
    "laterne kaputt in der musterstr. 12": "musterstr. 12",
    "Schlagloch in der Musterstrasse5": "Musterstrasse5",
    "Müll vor der Anna-Muster-Str. 5-7": "Anna-Muster-Str. 5-7",
    "Schild fehlt, Beispieler Straße Ecke Musterweg": "Beispieler Straße Ecke Musterweg",
    "Der Radweg am Rheinufer ist kaputt": "Radweg am Rheinufer",
    "Müll am Dom": "Dom",
    "muell am rudolfplatz": "rudolfplatz",
    "Laterne aus in der Venloer": "Venloer",
    "Am alten Markt liegt Müll": "alten Markt",
    "Scherben an der Haltestelle Neumarkt": "Haltestelle Neumarkt",
    "Wilder Müll in Köln-Ehrenfeld": "Köln-Ehrenfeld",
    "Loch auf der A57": "A57",
    "Müll hinter dem Aldi": "hinter dem Aldi",
    "Die Schulstraße 7 ist dunkel": "Schulstraße 7",
    # Other word endings, lower case and other cities
    "Baum umgestürzt im Englischen Garten in München": "Englischen Garten in München",
    "Schild fehlt in der Äußeren Bayreuther Straße": "Äußeren Bayreuther Straße",
    "müll am aachener weiher": "aachener weiher",
    "Altes Fahrrad seit Monaten am Plärrer angekettet": "Plärrer",
    "Müll auf dem Marktplatz in Bonn": "Marktplatz in Bonn",
    "schmiererei an der hauswand ubierring 12": "ubierring 12", "schranke kaputt dellbrück": "dellbrück",
    "einkaufswagen liegt im rhein": "rhein", "Müll in St. Johannis": "St. Johannis", "Der Dichtungsring ist kaputt": None,
    "Wurzeln auf dem Radweg nach Heinersreuth": "Radweg nach Heinersreuth",
    # A street between two others, and words that only look like a name
    "Loch in der Musterstraße zwischen Beispielweg und Testallee": "Musterstraße zwischen Beispielweg und Testallee",
    "Scherben, Musterstr. 5, Ecke Beispielweg 7": "Musterstr. 5, Ecke Beispielweg 7",
    "Bitte die Linie in weiß markieren": None, "Müll liegt im Feld": None, "Oder ist das normal?": None,
    "Hier steht ein großer Baum neben dem neuen Haus": None, "Die Laterne nervt, weil er so flackert": None,
    "Müll weg": None, "Kein Platz für Kinderwagen": None, "Dunkler Weg ohne Licht": None, "Mein Heimweg ist dunkel": None,
    "Loch in der Einbahnstraße": None, "Die Straße ist kaputt": None,
    "Der Hering stinkt": None, "Das Loch ist 5 cm tief": None, "": None,
    # A town belongs to the building or the street in front of it
    "In der Nähe von Uni Bayreuth gibt es kein Licht.": "In der Nähe von Uni Bayreuth", "uni bayreuth licht aus": "uni bayreuth",
    "An der Uni Köln ist die Laterne kaputt": "Uni Köln", "Laterne an der TU München flackert": "TU München",
    "Vor der Mensa der Uni Bayreuth ist ein Loch": "Mensa der Uni Bayreuth", "Müll am Hauptbahnhof München": "Hauptbahnhof München",
    "goethestr 5 bayreuth müll": "goethestr 5 bayreuth", "Schlagloch, 95444 Bayreuth": "95444 Bayreuth", "Müll in Berlin-Mitte": "Berlin-Mitte",
    "In Bayreuth am Bahnhof liegt Müll": "Bayreuth am Bahnhof", "Loch zwischen Bayreuth und Kulmbach": "zwischen Bayreuth und Kulmbach",
    # The problem itself is no street name
    "Dreckige Straße": None, "Verdreckter Weg": None, "Sperrmüll Straße": None, "Mülleimer Straße": None, "Kopfsteinpflasterstraße kaputt": None, "Kletterspielplatz gesperrt": None,
    "Leipziger Straße dreckig": "Leipziger Straße", "Wetzlaer Straße Müll": "Wetzlaer Straße", "Müll in der Muster Straße": "Muster Straße",
    # A typing mistake, and a town that is not in the list
    "In der Nähe von Rotmaincenter muss ich lange warten": "In der Nähe von Rotmaincenter", "In der Nähe von Bayreuth liegt sehr viel Müll am Rand": "In der Nähe von Bayreuth",
    "Loch in der Musterstrase 5": "Musterstrase 5", "Müll in Musterdorf": "Musterdorf", "Müll in Säcken": None, "Der Weg ist in Ordnung": None,
}
# Places without a name are only used if the message has no other place
PLACES_WITHOUT_NAME = {
    "Loch vor der Mensa": "Mensa", "Müll am Bahnhof": "Bahnhof", "Der Gehweg vor dem Supermarkt ist kaputt": "Gehweg vor dem Supermarkt",
    "Müll zwischen Bahnhof und Rathaus": "zwischen Bahnhof und Rathaus", "licht kaputt schule": "schule", "Müll in Köln": "Köln",
    "Dunkel auf dem Weg zur Uni": "Weg zur Uni", "Hole in front of the library": "library",
    "Ein altes Auto vor meinem Haus.": "vor meinem Haus", "In unserer Straße liegt Müll": "In unserer Straße", "Bei uns im Hof liegt Müll": "Bei uns im Hof",
    "Im Zentrum ist es zu dunkel": "Zentrum", "Müll in der City": "City", "Im Wald liegt Müll": "Wald", "Hinter dem Haus liegt Müll": "Hinter dem Haus", "Bei uns im Ort ist es dunkel": "Bei uns im Ort",
    "Auf dem Parkplatz vor der Schule liegt Müll": "Parkplatz vor der Schule",
}
DANGERS = {
    "Gestern ist fast jemand gestürzt": True, "Die Ampel ist komplett ausgefallen": True, "Gullideckel fehlt": True,
    "Auf dem Spielplatz liegen Glasscherben": True, "Ein Ast droht abzubrechen": True, "Kabel hängen aus der Laterne": True,
    "Auf der Treppe ist kein Licht mehr": True, "Die Platten auf dem Gehweg stehen hoch": True, "ampel bleibt immer rot": True,
    "Das Schild liegt auf dem Radweg": True, "Es riecht nach Gas": True, "Schlagloch": True,
    "Hier fehlt ein Gullydeckel": True, "Die Ampel an der Kreuzung funktioniert nicht": True, "Es brennt!": True,
    "Gestern ist eine Frau ausgerutscht": True, "Man muss auf die Straße ausweichen": True,
    "Die Ampel an der Venloer Str. / Ecke Innere Kanalstraße geht nicht": True, "Ein Stoppschild fehlt": True,
    "Die Baustelle ist nicht richtig abgesperrt": True, "Die Ampel ist zu kurz grün. So geht es nicht!": False,
    "Der Zaun am Teich ist kaputt, da kann ein Kind reinfallen": True, "Vom Haus fallen Steine auf den Gehweg": True,
    "Mehrere Bauzäune sind umgekippt und liegen auf dem Gehweg": True, "Das Loch in der Stadtkasse wird größer": False,
    "Mit dem Kinderwagen kommt man nicht durch": False, "Das Geländer an der Treppe ist lose": True,
    "Die Laterne brennt nicht": False, "Im Tornetz ist ein großes Loch": False, "Das Loch wurde repariert, danke!": False,
    "Die Ampel ist nicht defekt, aber die Grünphase ist zu kurz": False,
    "Es besteht keine Gefahr": False, "Es ist nicht gefährlich, nur dreckig": False, "Zum Glück wurde niemand verletzt": False,
    "Der Bus ist ohne mich gefahren": False, "Seit ungefähr drei Wochen": False, "Am Straßenrand steht ein altes Sofa": False,
    # The city calls a traffic light "LZA". And some harmless words look like a danger
    "Die LZA ist seit gestern ausgefallen": True, "Eichenprozessionsspinner im Baum am Spielplatz": True, "Auf dem Weg liegt eine zerschlagene Flasche": True,
    "Ölspur auf der Straße": True, "Reifen auf der A9": True, "Auf der Autobahn liegt ein Brett": True, "Reifen am Straßenrand": False,
    "Die Glühbirne ist defekt": False, "Wir sind gestern mit der Bahn nach Bonn gefahren": False, "Der Gully droht zu verstopfen": False,
    "In der Kanalstraße steht ein Schild zu weit weg": False,
    # The same problem in other words, and words that only look like a danger
    "Ampel kaputt": True, "Die Ampel ist defekt": True, "Fassade bröckelt": True, "Die Straße ist glatt": True, "Hinter der Hecke ist ein tiefes Loch": True, "Das Loch ist nicht geschlossen": True,
    "Ich muss in 3 Sekunden eine große straße überqueren!": True, "Man kommt nur rüber, wenn man es in vier Sekunden schafft": True, "Grünphase zu kurz": False,
    "Nach 30 Sekunden kann ich die Straße überqueren": False,
    "Ampel": False, "Schaukel": False, "Licht brennt den ganzen Tag": False, "Kippen vor dem Eingang": False, "Loch im Fahrradreifen": False,
    "Die Laterne flackert": False, "Hier steht ein Unfallwagen": False, "Die Hecke muss geschnitten werden": False, "": False,
}


@needs_node
def test_rules_find_place_and_danger(model, tmp_path):
    save_small_model(model, tmp_path / "model.json")
    texts = [*PLACES, *PLACES_WITHOUT_NAME, *DANGERS]
    forms = dict(zip(texts, classify_in_node(texts, tmp_path / "model.json"), strict=True))
    assert {text: forms[text]["place"] for text in PLACES} == PLACES
    assert all(forms[text]["placeHasName"] == (place is not None) for text, place in PLACES.items())
    assert {text: forms[text]["place"] for text in PLACES_WITHOUT_NAME} == PLACES_WITHOUT_NAME
    assert not any(forms[text]["placeHasName"] for text in PLACES_WITHOUT_NAME)
    assert {text: forms[text]["danger"] == "yes" for text in DANGERS} == DANGERS


@needs_node
def test_topic_does_not_depend_on_the_place():
    texts = ["Müll", "Müll am Hauptbahnhof", "Müll in der Laternengasse 5", "müll am rudolfplatz"]
    answers = classify_in_node(texts)
    assert {(answer["results"][0]["category"], answer["sure"]) for answer in answers} == {("Wilder Müll", True)}


@needs_node
def test_negated_and_repaired_problems_are_no_problem():
    texts = ["Hier liegt kein Müll, alles sauber", "Das Schlagloch wurde repariert, danke", "Die Ampel ist nicht kaputt", "Die Laterne geht wieder", "Der Müll ist weg", "Die Ampel funktioniert super"]
    for answer in classify_in_node(texts):
        assert answer["results"][0]["category"] == NO_TOPIC


def find_topics(texts):
    return [(answer["results"][0]["category"], answer["sure"]) for answer in classify_in_node(texts)]


@needs_node
def test_problems_inside_a_building_have_no_topic():
    texts = ["Heizung kaputt", "Der Wasserhahn tropft", "Lampe in der Küche defekt", "Abfluss in der Dusche verstopft", "Licht im Treppenhaus geht nicht"]
    assert find_topics(texts) == [(NO_TOPIC, True)] * len(texts)
    mine = ["Mein Fahrrad ist kaputt", "Mein Auto springt nicht an.", "Meine Uhr geht nicht"]
    assert find_topics(mine) == [(NO_TOPIC, True)] * len(mine)
    assert find_topics(["Meine Straße ist kaputt", "Meine Straße ist dreckig"]) == [("Defekte Oberfläche", True), ("Wilder Müll", True)]
    assert find_topics(["Graffiti in der Grundschule", "Klettergerüst in der Kita kaputt"]) == [("Graffiti", True), ("Spiel- und Bolzplätze", True)]
    # The same words outside
    assert find_topics(["Gully verstopft, Wasser im Keller", "Kaputte Waschmaschine auf dem Gehweg"]) == [("Gully verstopft", True), ("Wilder Müll", True)]


@needs_node
def test_drain_covers_belong_to_the_street():
    texts = ["Kanaldeckel klappert", "Gullydeckel fehlt vor der Mensa", "Der Gullydeckel ist mit Laub verstopft"]
    assert find_topics(texts) == [("Defekte Oberfläche", True), ("Defekte Oberfläche", True), ("Gully verstopft", True)]


# "vor meiner Haustür" is typical for messages without a topic, but it is not the problem
@needs_node
def test_second_look_ignores_where_it_is():
    assert [topic for topic, _ in find_topics(["Straße kaputt vor meiner Haustür", "Die Straße ist kaputt am Bahnhof"])] == ["Defekte Oberfläche"] * 2
    assert find_topics(["Hallo", "Falschparker auf dem Radweg"]) == [(NO_TOPIC, True)] * 2


# "Straße" and "ist" are in messages about all topics. Only the problem decides
@needs_node
def test_only_the_problem_decides():
    expected = {
        "dreckig": "Wilder Müll", "total vermüllt": "Wilder Müll", "kaputt": "Defekte Oberfläche", "nicht beleuchtet": "Straßenbeleuchtung", "zugeparkt": NO_TOPIC,
    }
    for problem, topic in expected.items():
        texts = [f"Die Straße vor meinem Haus ist {problem}.", f"Unser Gehweg ist {problem}", f"Mich nervt, dass der Weg {problem} ist"]
        assert find_topics(texts) == [(topic, True)] * len(texts)


# The first thing somebody types is short and simple. An earlier version took "Weg" for "gone"
@needs_node
def test_simple_messages_about_ways():
    ways = ["Straße", "Weg", "Gehweg", "Bürgersteig", "Radweg", "Fußweg"]
    for problem, topic in {"kaputt": "Defekte Oberfläche", "dreckig": "Wilder Müll", "dunkel": "Straßenbeleuchtung"}.items():
        texts = [f"{way} {problem}" for way in ways] + [f"{'Die' if way == 'Straße' else 'Der'} {way} ist {problem}" for way in ways]
        assert find_topics(texts) == [(topic, True)] * len(texts)


# With only two answers, scikit-learn saves one row of weights. The public file needs two
@needs_node
def test_browser_calculates_two_answers_like_python(tmp_path):
    texts = ["da tritt ein kind rein", "ein kind blutet", "da steht ein altes rad", "der bus ist weg"] * 3
    model = train_model(texts, ["yes", "yes", "no", "no"] * 3, [1.0] * 12, min_texts=2)
    save_small_model(model, tmp_path / "model.json")
    new_texts = ["ein kind steht da", "der alte bus", ""]
    for scores, answer in zip(model.predict_proba(new_texts), classify_in_node(new_texts, tmp_path / "model.json"), strict=True):
        for item in answer["results"]:
            assert item["score"] == pytest.approx(scores[["no", "yes"].index(item["category"])], abs=0.01)


# No rule knows these words, but the danger model does
@needs_node
def test_model_finds_danger_in_other_words():
    texts = ["Da tritt noch ein Kind rein", "Heizung ausgefallen", "Mein Hund ist weggelaufen", "Hallo, tolle Seite!"]
    assert [answer["danger"] for answer in classify_in_node(texts)] == ["yes", "no", "no", "no"]


# A pause in the middle of a sentence is not the end. The page only reads the finished part
@needs_node
def test_page_waits_for_the_rest_of_the_sentence():
    expected = {
        # The noun is missing, or the text only says where or when
        "Ein altes": ["", True], "Eine kaputte": ["", True], "Vor meinem Haus": ["", True], "Auf der Straße ist": ["", True], "Seit gestern": ["", True], "Hallo": ["", True], "Kaputt": ["", True],
        "Müll auf dem": ["Müll", True], "Uni Bayreuth": ["Uni Bayreuth", True],
        # "Gehwegplatten" ends like "gesperrten", but it is a noun
        "Die Gehwegplatten": ["Die Gehwegplatten", False], "Die gesperrten": ["", True],
        # These messages are finished
        "Müll": ["Müll", False], "Ein altes Auto": ["Ein altes Auto", False], "Laterne kaputt": ["Laterne kaputt", False], "Heizung geht nicht an": ["Heizung geht nicht an", False],
        "Dreckige Straße": ["Dreckige Straße", False], "Straße reinigen": ["Straße reinigen", False], "Das Geländer ist lose": ["Das Geländer ist lose", False],
        "Mich nervt, dass die Straße dreckig ist": ["Mich nervt, dass die Straße dreckig ist", False], "Lange Straße": ["", True], "Der Gehweg": ["", True],
        "Vor meinem Haus ist es dunkel": ["Vor meinem Haus ist es dunkel", False], "Laterne in Bayreuth kaputt": ["Laterne in Bayreuth kaputt", False],
    }
    code = """
        import { readFileSync } from "node:fs";
        import { findPlace, prepareNames } from "./demo/places.js";
        import { readSentence } from "./demo/sentence.js";
        const names = prepareNames(JSON.parse(readFileSync("demo/names.json", "utf-8")));
        const read = (text) => { const { finished, waits } = readSentence(text, findPlace(text, names)); return [finished.trim(), waits]; };
        console.log(JSON.stringify(JSON.parse(readFileSync(0, "utf-8")).map(read)));
    """
    answer = subprocess.run(["node", "--input-type=module", "-e", code], input=json.dumps(list(expected)), capture_output=True, encoding="utf-8", check=True)
    assert dict(zip(expected, json.loads(answer.stdout), strict=True)) == expected


@needs_node
def test_a_clear_topic_stays_while_it_is_still_the_first_guess():
    code = """
        import { isStillFirstGuess } from "./demo/topic.js";
        const answer = (category, score) => ({ results: [{ category, score }] });
        console.log(JSON.stringify([
          isStillFirstGuess(answer("Schrott-Kfz", 0.4), "Schrott-Kfz"), isStillFirstGuess(answer("Schrott-Kfz", 0.2), "Schrott-Kfz"),
          isStillFirstGuess(answer("Wilder Müll", 0.4), "Schrott-Kfz"), isStillFirstGuess(answer("Schrott-Kfz", 0.4), ""),
          isStillFirstGuess(answer("Kein passendes Thema", 0.4), "Kein passendes Thema"),
        ]));
    """
    answer = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, encoding="utf-8", check=True)
    assert json.loads(answer.stdout) == [True, False, False, False, False]
    # The words about the place do not take the topic away
    assert find_topics(["Es gibt ein altes Auto vor meinem Haus. Gegenüber der Universität"]) == [("Schrott-Kfz", True)]


@needs_node
def test_visitor_messages_give_the_published_result():
    assert measure() == read_json(RESULT_FILE)


def test_messages_can_have_two_right_topics_or_none():
    messages = [
        {"text": "a", "topic": "Müll", "also_ok": ["Weg"]}, {"text": "b", "topic": "Müll", "also_ok": []},
        {"text": "c", "topic": None, "also_ok": []}, {"text": "d", "topic": None, "also_ok": []},
    ]
    best = [{"category": name, "sure": sure} for name, sure in [("Weg", True), ("Licht", True), (NO_TOPIC, True), ("Müll", False)]]
    scores = score_messages(messages, best)
    assert (scores["right"], scores["sure_but_wrong"]) == (0.5, 0.5)
    assert (scores["no_topic_recognised"], scores["sure_of_a_wrong_topic"]) == (0.5, 0.0)


def test_public_model_has_no_digits(model):
    assert any(re.search(r"\d", piece) for piece in model[0].get_feature_names_out())
    assert not any(re.search(r"\d", piece) for piece in make_small_model(model)["pieces"])


def test_published_model_has_only_short_parts_of_words():
    published = json.loads((DEMO / "model.json").read_text(encoding="utf-8"))
    assert set(published) == {"categories", "start_values", "weight_step", "pieces", "importance", "weights"}
    # The 17 topics and one answer for everything else
    assert len(published["categories"]) == 18 and NO_TOPIC in published["categories"]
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
    # The only requests load the five files of the demo
    assert re.findall(r"fetch\([^)]*\)", code) == ['fetch(file, { cache: "no-cache" })']
    assert re.findall(r"\bload\(([^)]*)\)", code) == ["file", '"model.json"', '"danger_model.json"', '"names.json"', '"facts.json"', '"map.json"']
    for word in ["XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource", "localStorage", "sessionStorage",
                 "indexedDB", "cookie", "innerHTML", "location", "history", "console."]:
        assert word not in code


def test_demo_is_not_published_without_a_contact():
    page = (DEMO / "legal.html").read_text(encoding="utf-8")
    # The repository only has the placeholder, never the real contact
    assert PLACEHOLDER in page
    with pytest.raises(SystemExit):
        fill_impressum(page, "")
    with pytest.raises(SystemExit):
        fill_impressum(page, "Erika Muster\nMusterweg 1")
    filled = fill_impressum(page, "Erika Muster\nerika@example.com\n")
    assert "Erika Muster<br>erika@example.com" in filled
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


# The page explains these answers, so they must stay the same after each training
@needs_node
def test_examples_on_the_page_give_the_described_answers():
    texts = re.findall(r'data-text="([^"]+)"', (DEMO / "index.html").read_text(encoding="utf-8"))
    forms = classify_in_node(texts)
    assert [(form["results"][0]["category"], form["sure"], form["place"], form["danger"]) for form in forms] == [
        ("Defekte Oberfläche", True, "Radweg in der Musterstraße 7", "yes"),
        ("Straßenbeleuchtung", True, "Beispielplatz", "no"),
        ("Wilder Müll", True, "Parkallee", "no"),
        # The three mistakes: the waste is lost, the irony is not understood, and the hedge is the real problem
        ("Kölner Grün", True, "Park", "no"),
        (NO_TOPIC, True, None, "no"),
        ("Defekte Verkehrszeichen", True, None, "yes"),
    ]


# The page must show the same numbers as the result files
def test_published_facts_fit_the_results():
    facts = json.loads((DEMO / "facts.json").read_text(encoding="utf-8"))
    demo = json.loads(Path("results/demo_final.json").read_text(encoding="utf-8"))
    llm = json.loads(Path("results/llm_test_examples.json").read_text(encoding="utf-8"))
    assert (facts["right"], facts["tested"]) == (demo["all"]["demo"]["accuracy"], demo["all"]["demo"]["reports"])
    assert facts["comparison"]["demo"] == demo["sample"]["demo"]["accuracy"]
    assert facts["comparison"]["language_model"] == llm["category"]["accuracy"]
    demo_answers, app_answers = demo["sample"]["danger"]["demo"], demo["sample"]["app"]["danger"]
    assert facts["dangers"] == {
        "tested": sum(app_answers["table"]["yes"].values()),
        "missed": {"demo": demo_answers["table"]["yes"]["no"], "app": app_answers["table"]["yes"]["no"]},
    }
    for category in facts["categories"]:
        assert category["right"] == demo["all"]["demo"]["categories"][category["name"]]["recall"]
