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
        ("Vom Musterufer bis zum Musterring 24 liegt Glas.", "Musterring 24"),
        ("In der Hauptstraße 5 liegt Müll.", "Hauptstraße 5"),
        ("Auf der Hauptstraße liegt Müll.", None),
        ("Auf der Musterer Hauptstraße 55 liegt Müll.", "Musterer Hauptstraße 55"),
        ("Bergisch Musterer Straße 102, Müll", "Bergisch Musterer Straße 102"),
        ("Hier Musterstraße 5, Müll", "Musterstraße 5"),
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
    [
        ("Tiefes Loch, Unfallgefahr!", "yes"),
        ("Man stolpert hier.", "yes"),
        ("Das ist gefährlich.", "yes"),
        ("Ein offenes Kabel an der Laterne.", "yes"),
        ("Ein Baum ist auf die Straße gefallen.", "yes"),
        ("Altes Sofa am Weg.", "no"),
        ("Keine Gefahr, nur ein Kratzer.", "no"),
        ("Seit ungefähr drei Wochen ist die Laterne aus.", "no"),
    ],
)
def test_find_danger(text, danger):
    assert find_danger(text) == danger
