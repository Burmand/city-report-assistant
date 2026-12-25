# Two very simple methods for place and danger, to compare them with the language model
# Start: python -m city_reports.simple_rules practice
# The word lists come from the training reports only
import argparse
import re
from pathlib import Path

from city_reports.files import read_json, read_lines, write_json
from city_reports.scoring import score_danger, score_places
from city_reports.settings import LABEL_DIR

ENDING = r"(?i:straße|strasse|str\b\.?|weg|platz|allee|ring|gasse|ufer|damm|markt|gürtel|wall|brücke|park)"
HOUSE_NUMBER = r"(?:\s?\d{1,3}(?:\s?[a-z]\b)?(?!\d))?"
SMALL_WORD = r"(?:D(?:er|ie|as|en|em|iese[rsnm]?)|I[mn]|A[mn]|Auf|Vom|Zum|Zur|Eine?[rnm]?|Unsere?[rnm]?|Jede[rn]?|Ganze|Bitte)"
# "Kalker" in "Kalker Hauptstraße" or "Bergisch" in "Bergisch Gladbacher Straße"
CITY_WORD = (
    rf"(?:(?!(?:{SMALL_WORD}|Hier|Leider|Hinter|Unter|Über|Aber|Immer|Wieder|Seiner|Ihrer)\b)"
    r"[A-ZÄÖÜ][\w-]*(?:er|isch) )"
)
STREET = re.compile(
    # "Musterstraße 5" or "Anna-Muster-Str. 5"
    rf"\b{CITY_WORD}?[A-ZÄÖÜ][\w-]*{ENDING}(?!\w){HOUSE_NUMBER}"
    # "Beispieler Straße 5", but not "Die Straße" or "Im Park"
    rf"|\b{CITY_WORD}?(?!{SMALL_WORD}\b)[A-ZÄÖÜ][\w-]+ {ENDING}(?!\w){HOUSE_NUMBER}"
)
# These words look like street names, but they do not say where the place is
NOT_A_NAME = re.compile(
    # "Hauptstraße 5" is a real address, "Hauptstraße" alone can be any large street
    r"^(?!hauptstra(?:ß|ss)e\s?\d)(?:(?:geh|rad|fu(?:ß|ss)|fahrrad|schul|bürger|fu(?:ß|ss)gänger|wald|feld)?(?:über)?weg"
    r"|(?:park|spiel|bolz|sport|stell|kinderspiel|markt)?platz|(?:einbahn|haupt|neben|spiel|fahrrad)?stra(?:ß|ss)e"
    r"|sackgasse|(?:fu(?:ß|ss)gänger|autobahn|eisenbahn)?brücke|(?:super)?markt|park|ufer)\b",
    re.IGNORECASE,
)
# "ungefähr" (about), "ungefährlich" (not dangerous) and "keine Gefahr" are no danger
DANGER = re.compile(
    r"(?<!keine )gefahr|(?<!un)gefähr|stolper|sturz|stürz|verletz|unfall|scherben|\bloch|löcher|schlagl"
    r"|stromkabel|offene[nmrs]? kabel|kabel häng|\bbaum\b[^.!?]{0,40}gefallen",
    re.IGNORECASE,
)


# Take the first street name with a house number, or else the first street name
def find_place(text: str) -> str | None:
    places = [match.group().strip() for match in STREET.finditer(text) if not NOT_A_NAME.match(match.group())]
    return next((place for place in places if re.search(r"\d", place)), places[0] if places else None)


# One danger word is enough for "yes". This method never says "not clear"
def find_danger(text: str) -> str:
    return "yes" if DANGER.search(text) else "no"


def main() -> None:
    parser = argparse.ArgumentParser()
    # Change the rules only with the practice reports. The test reports are for the finished rules
    parser.add_argument("set_name", choices=["practice", "test"])
    set_name = parser.parse_args().set_name

    reports = read_lines(LABEL_DIR / f"{set_name}_reports.jsonl")
    labels = read_json(LABEL_DIR / f"{set_name}_labels.json")
    results = {
        "place": score_places(
            [labels[report["id"]]["place"] for report in reports],
            [find_place(report["text"]) for report in reports],
        ),
        "danger": score_danger(
            [labels[report["id"]]["danger"] for report in reports],
            [find_danger(report["text"]) for report in reports],
        ),
    }
    print(results)
    write_json(Path(f"results/simple_rules_{set_name}.json"), results)


if __name__ == "__main__":
    main()
