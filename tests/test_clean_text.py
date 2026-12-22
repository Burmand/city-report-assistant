# All names, numbers and texts here are invented
import pytest

from city_reports.clean_text import clean_text


@pytest.mark.parametrize(
    "text",
    [
        "Die Laterne ist kaputt.\r\n\r\nMit freundlichen Grüßen\r\nErika Beispiel",
        "Die Laterne ist kaputt. MfG E. Beispiel",
        "Die Laterne ist kaputt.\nM. f. G.\nErika Beispiel",
        "Die Laterne ist kaputt.\nLg Erika",
        "Die Laterne ist kaputt.\nGruss,\nErika Beispiel\nBeispielweg 5\n50667 Köln",
    ],
)
def test_signature_is_removed(text):
    assert clean_text(text) == "Die Laterne ist kaputt."


def test_text_after_an_early_greeting_is_kept():
    text = "Viele Grüße aus Nippes, hier liegt seit Tagen ein Sofa auf dem Gehweg."
    assert clean_text(text) == text


@pytest.mark.parametrize(
    "text",
    ["Bitte reparieren. Vielen Dank!\nErika Beispiel", "Bitte reparieren. Danke im Voraus.\nE. Beispiel"],
)
def test_name_after_thanks_is_hidden(text):
    result = clean_text(text)
    assert "Beispiel" not in result
    assert result.endswith("[NAME]")


@pytest.mark.parametrize(
    "plate",
    ["K-XY 123", "K - XY - 123", "K- XY123", "K-XY-1234", "K XY 123", "BM-XY1919", "k-xy 123", "PB: XY 321"],
)
def test_number_plate_is_hidden(plate):
    assert clean_text(f"Auto {plate} steht dort") == "Auto [KENNZEICHEN] steht dort"


@pytest.mark.parametrize("plate", ["123-XYZ", "123XYZ", "12 AB CD"])
def test_other_plate_after_the_word_kennzeichen_is_hidden(plate):
    assert clean_text(f"Roller, Kennzeichen: {plate}") == "Roller, Kennzeichen: [KENNZEICHEN]"


@pytest.mark.parametrize("phone", ["0221 123-4567", "0221/1234567", "01601234567", "+49 160 1234567", "(0221) 1234567"])
def test_phone_number_is_hidden(phone):
    assert clean_text(f"Tel. {phone} am Abend") == "Tel. [TELEFON] am Abend"


def test_email_link_and_vehicle_number_are_hidden():
    text = "erika@example.com https://example.com/x WVWZZZ1JZXW000001"
    assert clean_text(text) == "[EMAIL] [LINK] [FAHRZEUGNUMMER]"


def test_iban_is_hidden():
    assert clean_text("Konto DE00 1234 5678 9012 3456 78 bitte") == "Konto [IBAN] bitte"


def test_unusual_greeting_is_found():
    assert clean_text("Die Laterne ist kaputt.\nMit verärgerten Grüßen\nErika Beispiel") == "Die Laterne ist kaputt."


def test_line_that_is_only_a_name_is_hidden():
    assert clean_text("Bitte zeitnah reparieren!\nErika Beispiel") == "Bitte zeitnah reparieren!\n[NAME]"


def test_names_after_title_and_introduction_are_hidden():
    assert clean_text("Ich sprach mit Herrn Dr. Beispiel.") == "Ich sprach mit Herrn [NAME]."
    assert clean_text("Mein Name ist Erika Beispiel") == "Mein Name ist [NAME]"


# These look similar to personal data but are useful for the category or the place
@pytest.mark.parametrize(
    "text",
    [
        "Ampel an der BAB A 57 seit 01.06.2026 defekt",
        "Laterne Nr. 12 in 50667 Köln, Aachener Straße 120",
        "Plakat DIN A 4 am Zaun",
        "Schrottfahrzeug ohne Kennzeichen seit 2 Wochen",
        "Vielen Dank für die Bearbeitung.",
        "Meine Frau ist gestürzt",
        "Die Laterne ist kaputt.\nErika Beispiel Straße 5",
        "Schild Z 283 fehlt (< 0,90 m)",
    ],
)
def test_useful_text_stays(text):
    assert clean_text(text) == text


def test_html_is_removed_and_empty_text_is_allowed():
    assert clean_text("<p>Fahrrad<br>kaputt</p>") == "Fahrrad\nkaputt"
    assert clean_text(None) == ""


# "Zora" is not in the list of first names, so only the greeting rule can find it
def test_names_after_two_greetings_are_removed():
    text = "Bitte erneut prüfen.\nMit freundlichen Grüßen\nZora Beispiel\n" + "Alte Nachricht dazu. " * 6
    result = clean_text(text + "\nMfG Max Muster")
    assert "Zora" not in result
    assert "Muster" not in result
