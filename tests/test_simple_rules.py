# All texts are invented
import pytest

from city_reports.simple_rules import find_danger, find_place


@pytest.mark.parametrize(
    "text, place",
    [
        ("In der Musterstraße 5 liegt Müll.", "Musterstraße 5"),
        ("An der Anna-Muster-Str. 12a ist die Laterne aus.", "Anna-Muster-Str. 12a"),
        ("Auf der Beispieler Straße fehlt ein Schild.", "Beispieler Straße"),
        ("Am Musterplatz ist die Ampel aus.", "Musterplatz"),
        ("Auf dem Gehweg am Musterring liegt Glas.", "Musterring"),
        ("Auf dem Gehweg liegt Müll.", None),
        ("Der Parkplatz ist voller Müll.", None),
        ("Die Straße ist kaputt.", None),
        ("Bitte abholen.", None),
    ],
)
def test_find_place(text, place):
    assert find_place(text) == place


@pytest.mark.parametrize(
    "text, danger",
    [("Tiefes Loch, Unfallgefahr!", "yes"), ("Man stolpert hier.", "yes"), ("Altes Sofa am Weg.", "no")],
)
def test_find_danger(text, danger):
    assert find_danger(text) == danger
