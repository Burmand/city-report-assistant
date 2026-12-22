# Remove personal data from a report text
# The rules find common patterns. They cannot find every name
import html
import re

# One part of a name, for example "Anna", "Meyer-Schulz" or "A."
NAME_PART = r"(?:[A-ZÄÖÜ][a-zäöüß]+(?:-[A-ZÄÖÜ][a-zäöüß]+)*|[A-ZÄÖÜ]\.)"
NAME = rf"{NAME_PART}(?:[ ]?{NAME_PART}){{0,2}}"

HTML_TAG = re.compile(r"</?(?:p|br|div|span|strong|b|i|em|ul|ol|li|a)\b[^>]*>", re.IGNORECASE)
LINK = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

# German bank account number: DE and 20 digits
IBAN = re.compile(r"\bDE ?\d{2}(?: ?\d){18}\b")

# Starts with 0 or +49 and has at least 7 more digits. Dots are not allowed, so dates stay
PHONE = re.compile(r"(?<![\w.])\(?(?:\+49|0)(?:[ \t/()-]{0,3}\d){7,13}(?![\w])")

# Vehicle identification number: 17 letters and digits
VEHICLE_NUMBER = re.compile(r"\b(?=[A-Z]*\d)(?=\d*[A-Z])[A-HJ-NPR-Z0-9]{17}\b")

PLATE_PATTERNS = [
    # K-AB 1234, K - AB - 123, K:AB 1234
    re.compile(r"\b[A-ZÄÖÜ]{1,3}\s?[-–:]\s?[A-Z]{1,2}\s?-?\s?\d{1,4}[EH]?\b"),
    # K AB 1234, but not BAB A 57 or DIN A 4
    re.compile(r"\b(?!BAB|DIN|LZA|KVB|PKW|LKW|AWB)[A-ZÄÖÜ]{1,3} [A-Z]{1,2} ?\d{2,4}[EH]?\b"),
    # k-ab 123
    re.compile(r"\b[a-zäöü]{1,3}-[a-z]{1,2}[ -]?\d{2,4}\b"),
]
# Other plates, for example of scooters, only directly after the word "Kennzeichen"
PLATE_AFTER_WORD = re.compile(
    r"([Kk]ennzeichen(?: ist| lautet)?\s*:?\s*)"
    r"(?=[A-Z -]*\d)(?=[\d -]*[A-Z])[A-Z0-9]{1,6}(?:[ -]?[A-Z0-9]{1,4}){0,3}\b"
)

GREETING = re.compile(
    r"\b(?:mit\s+\w+\s+|(?:freundlich|best|viel|lieb|herzlich|schön)\w*\s+)?gr(?:u|ü|ue)(?:ß|ss)e?n?\b"
    r"|\bm\.? ?f\.? ?g\b\.?|\b[lv]g\b|\bhochachtungsvoll\b",
    re.IGNORECASE,
)
# A name at the very end, after "Danke" or "Vielen Dank im Voraus"
NAME_AFTER_THANKS = re.compile(
    rf"(\b[Dd]ank(?:e|eschön)?\b(?: im [Vv]oraus)?[ ]*(?:[.,!]+\s*|\s*\n\s*))(?!Siehe|Stadt){NAME}[\s.,]*$"
)
NAME_AFTER_TITLE = re.compile(rf"\b(Herrn?|Frau|Familie)\s+(?:Dr\.\s*)?(?:[A-ZÄÖÜ]\.\s*)?{NAME_PART}")
NAME_AFTER_INTRODUCTION = re.compile(rf"\b([Mm]ein Name ist|[Ii]ch hei(?:ß|ss)e)\s+{NAME}")

# Common first names, to find a line that is only a name, for example "Erika Beispiel"
# Streets such as "Klaus-Muster-Straße" are not touched
FIRST_NAMES = """
Achim Alexander Alexandra Ali Andrea Andreas Angela Angelika Anja Anke Anna Anne Annette Antje
Astrid Axel Barbara Beate Bernd Bernhard Bettina Birgit Björn Brigitte Carina Carola Carsten
Christa Christian Christiane Christina Christine Christoph Claudia Cornelia Daniel Daniela David
Dennis Detlef Dieter Dirk Doris Elisabeth Elke Erika Eva Fabian Felix Florian Frank Franz Friedrich
Gabriele Georg Gerd Gerhard Gisela Günter Günther Hans Harald Heike Heiko Heinz Helga Helmut Hendrik
Holger Ingo Ingrid Irina Jan Jana Jens Joachim Jochen Johannes Jonas Jörg Josef Julia Jürgen Jutta
Kai Karin Karl Katharina Kathrin Katja Katrin Kerstin Kirsten Klaus Kristina Lars Laura Lena Lisa
Lothar Lukas Manfred Manuela Marc Marcel Marco Marcus Maria Marie Marina Mario Marion Markus Martin
Martina Mathias Matthias Max Mehmet Melanie Michael Michaela Mike Monika Moritz Nadine Nicole Nils
Nina Norbert Olaf Oliver Patrick Paul Peter Petra Philipp Rainer Ralf Regina Reinhard Renate René
Robert Roland Rolf Rüdiger Sabine Sabrina Sandra Sarah Sebastian Silke Silvia Simon Simone Sonja
Stefan Stefanie Steffen Stephan Stephanie Susanne Sven Tanja Theo Thomas Thorsten Tim Tobias
Torsten Udo Ulrich Ulrike Ursula Ute Uwe Vera Volker Walter Werner Wilhelm Wolfgang
""".split()
LINE_WITH_ONLY_A_NAME = re.compile(
    rf"^(?:{'|'.join(FIRST_NAMES)}) {NAME_PART}(?: {NAME_PART})?[ .,]*$", re.MULTILINE
)

# A normal signature is short: a name and maybe an address
MAX_SIGNATURE_WORDS = 15
MIN_WORDS_BEFORE_SIGNATURE = 3


# Cut the text at the closing greeting, because a name and sometimes an address follow
def remove_signature(text: str) -> str:
    for greeting in GREETING.finditer(text):
        before, after = text[: greeting.start()], text[greeting.end() :]
        if len(before.split()) >= MIN_WORDS_BEFORE_SIGNATURE and len(after.split()) <= MAX_SIGNATURE_WORDS:
            text = before
            break
    # An earlier greeting is not at the end, so only hide the name directly after it
    return re.sub(
        rf"({GREETING.pattern})([\s,.!]+)(?-i:{NAME})(?=\s*(?:\n|$))",
        r"\1\2[NAME]",
        text,
        flags=re.IGNORECASE,
    )


# Keep line breaks, but remove double spaces and empty lines
def remove_extra_spaces(text: str) -> str:
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def clean_text(text: str | None) -> str:
    text = html.unescape(text or "").replace("\r\n", "\n").replace("\xa0", " ")
    text = HTML_TAG.sub("\n", text)
    text = remove_extra_spaces(text)

    text = LINK.sub("[LINK]", text)
    text = EMAIL.sub("[EMAIL]", text)
    text = IBAN.sub("[IBAN]", text)
    text = VEHICLE_NUMBER.sub("[FAHRZEUGNUMMER]", text)
    text = PHONE.sub("[TELEFON]", text)
    for pattern in PLATE_PATTERNS:
        text = pattern.sub("[KENNZEICHEN]", text)
    text = PLATE_AFTER_WORD.sub(r"\1[KENNZEICHEN]", text)

    text = remove_signature(text)
    text = NAME_AFTER_THANKS.sub(r"\1[NAME]", text)
    text = LINE_WITH_ONLY_A_NAME.sub("[NAME]", text)
    text = NAME_AFTER_TITLE.sub(r"\1 [NAME]", text)
    text = NAME_AFTER_INTRODUCTION.sub(r"\1 [NAME]", text)

    return remove_extra_spaces(text)
