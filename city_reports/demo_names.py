# Load the names of streets, stops, parks and buildings for the online demo
# Köln has all names. Many visitors live somewhere else, so the best known places of 64 other cities are there too
# Start: python -m city_reports.demo_names
# The names come from OpenStreetMap (licence ODbL), the districts from the city of Köln
import json
import re
from collections import Counter
from pathlib import Path

import httpx

from city_reports.files import read_json, read_lines
from city_reports.settings import BORDER_DIR, DATASET_DIR

SERVER = "https://overpass-api.de/api/interpreter"
NAMES_FILE = Path("demo/names.json")
QUERY = """[out:json][timeout:90];area["name"="Köln"]["admin_level"="6"]->.koeln;(
way(area.koeln)["highway"]["name"];
node(area.koeln)["railway"~"tram_stop|station|halt"]["name"];node(area.koeln)["highway"="bus_stop"]["name"];
nwr(area.koeln)["place"="square"]["name"];nwr(area.koeln)["leisure"~"park|garden|nature_reserve|stadium"]["name"];
nwr(area.koeln)["natural"="water"]["name"];nwr(area.koeln)["bridge"]["name"];nwr(area.koeln)["man_made"="bridge"]["name"];
nwr(area.koeln)["tourism"~"museum|attraction|zoo"]["name"];nwr(area.koeln)["building"~"church|cathedral|chapel"]["name"];
nwr(area.koeln)["amenity"~"theatre|library|hospital|university|townhall|arts_centre|marketplace"]["name"];
);out tags;"""
OTHER_CITIES = (
    "Berlin|Hamburg|München|Frankfurt am Main|Stuttgart|Düsseldorf|Leipzig|Dortmund|Essen|Bremen|Dresden|Hannover|Nürnberg"
    "|Duisburg|Bochum|Wuppertal|Bielefeld|Bonn|Münster|Mannheim|Karlsruhe|Augsburg|Wiesbaden|Aachen|Kiel"
    "|Freiburg im Breisgau|Mainz|Lübeck|Erfurt|Rostock|Kassel|Potsdam|Saarbrücken|Leverkusen|Heidelberg|Darmstadt"
    "|Regensburg|Ingolstadt|Würzburg|Fürth|Ulm|Wolfsburg|Göttingen|Koblenz|Erlangen|Jena|Trier|Bayreuth|Bamberg|Coburg"
    "|Kulmbach|Hof|Schweinfurt|Aschaffenburg|Landshut|Passau|Rosenheim|Kempten .Allgäu.|Amberg|Weiden in der Oberpfalz"
    "|Schwabach|Ansbach|Forchheim|Herzogenaurach|Straubing"
)
# A place with an article in Wikidata is well known
OTHER_QUERY = f"""[out:json][timeout:180];
area["boundary"="administrative"]["admin_level"~"^(4|6|8)$"]["name"~"^({OTHER_CITIES})$"]->.a;(
nwr(area.a)["place"~"^(square|suburb|quarter|neighbourhood|borough)$"]["wikidata"]["name"];
nwr(area.a)["leisure"~"^(park|garden|stadium)$"]["wikidata"]["name"];nwr(area.a)["railway"~"^(station|halt)$"]["name"];
nwr(area.a)["natural"="water"]["wikidata"]["name"];nwr(area.a)["shop"="mall"]["wikidata"]["name"];
nwr(area.a)["tourism"~"^(attraction|zoo)$"]["wikidata"]["name"];nwr(area.a)["highway"="pedestrian"]["wikidata"]["name"];
);out tags;"""
# All towns in Germany and all municipalities in Bavaria
TOWN_QUERY = """[out:json][timeout:180];area["ISO3166-1"="DE"]["admin_level"="2"]->.d;
area["name"="Bayern"]["admin_level"="4"]->.b;(node(area.d)["place"~"^(city|town)$"]["name"];
rel(area.b)["boundary"="administrative"]["admin_level"="8"]["name"];);out tags;"""
# The page finds names with these endings without a list
STREET_ENDING = re.compile(r"(?:straße|str\.|weg|platz|allee|gasse|ufer|damm|markt|gürtel|wall|brücke|pfad|ring)$", re.IGNORECASE)
# Many buildings are not useful as a place, for example "Seelöwe" in the zoo
USEFUL = re.compile(
    r"(?:weiher|see|kirche|museum|theater|bad|brücke|krankenhaus|park|klinik|bibliothek|bahnhof|zoo|burg|pforte"
    r"|philharmonie|oper|stadion|platz|garten|gärten|aue|groov|campus|hafen|gymnasium|schule|halle|universität)(?:\b|$)"
    r"|^(?:St\.|Sankt|Groß St\.) ", re.IGNORECASE)
# Names that are also normal words
NORMAL_WORDS = {
    "S", "Im Park", "Auf der Höhe", "Am Rande", "Die Drei", "Die Zwei", "Weiler", "Im Teich", "Am Marktplatz",
    "Am Kindergarten", "Am Bahnhof", "Rathaus", "Universität", "Feuerwache", "Wildpark", "Freie Erde", "Schule", "Kirche",
    "Friedhof", "Krankenhaus", "Sportplatz", "Im Garten", "Am Wald", "Stadtautobahn", "Wolke", "Hundeschule",
    "Friedenswald", "Wasserwerk", "Schulbus", "Marktbrunnen", "Wasserspeier", "Buch", "Haar", "Motten", "Rain", "Train", "Wehr",
    "Großer Baum", "Großes Fass", "Alter Teich", "Großer Teich", "Grüner Teich", "Großer Stern", "Kleiner Stern", "Brunnen II",
    "Brunnen mit Fontäne", "Am Turm", "Am Schein", "Unteres Tor", "Oberes Tor", "Blaue Terrasse", "Bezirk Mitte",
    "Ludwig van Beethoven", "Deutsche Eiche", "Farngarten", "Säufer", "Weißer", "Feld", "Süd", "Hunde-Freilauffläche",
}
# Names that people use, but that are not on the map
EXTRA_AREAS = [
    "Kölner Dom", "Köln Hbf", "Bonner Verteiler", "Milchmädchen", "Zülpicher Viertel", "Fernsehturm", "Colonius",
    "Unicenter", "Bastei", "Zentralbibliothek", "Köln Arcaden", "Severinstor", "Eigelsteintor", "Hahnentor", "Rheinauhafen", "Rheinboulevard",
]
EXTRA_DISTRICTS = [
    "Agnesviertel", "Belgisches Viertel", "Kwartier Latäng", "Südstadt", "Nordstadt", "Innenstadt", "Altstadt",
]
# Large cities are in the reports too, so the filter for normal words would remove them
EXTRA_TOWNS = [
    "Aachen", "Amberg", "Ansbach", "Aschaffenburg", "Augsburg", "Bamberg", "Bayreuth", "Bergheim",
    "Bergisch Gladbach", "Berlin", "Bielefeld", "Bochum", "Bonn", "Bornheim", "Bottrop", "Braunschweig", "Bremen",
    "Bremerhaven", "Brühl", "Chemnitz", "Coburg", "Cottbus", "Darmstadt", "Dormagen", "Dortmund", "Dresden",
    "Duisburg", "Düsseldorf", "Erftstadt", "Erfurt", "Erlangen", "Forchheim", "Frankfurt", "Frechen", "Freiburg",
    "Fürth", "Gelsenkirchen", "Graz", "Göttingen", "Hagen", "Hamburg", "Hamm", "Hannover", "Heidelberg", "Heilbronn",
    "Herzogenaurach", "Hildesheim", "Hürth", "Ingolstadt", "Jena", "Karlsruhe", "Kassel", "Kempten", "Kerpen", "Kiel",
    "Koblenz", "Krefeld", "Kulmbach", "Landshut", "Leipzig", "Leverkusen", "Ludwigshafen", "Lübeck", "Magdeburg",
    "Mainz", "Mannheim", "Moers", "Mönchengladbach", "München", "Münster", "Neuss", "Nürnberg", "Oberhausen",
    "Oldenburg", "Osnabrück", "Paderborn", "Passau", "Pforzheim", "Potsdam", "Pulheim", "Regensburg", "Remscheid",
    "Reutlingen", "Rosenheim", "Rostock", "Saarbrücken", "Salzburg", "Salzgitter", "Schwabach", "Schweinfurt",
    "Siegburg", "Siegen", "Solingen", "Stuttgart", "Trier", "Troisdorf", "Ulm", "Weiden", "Wesseling", "Wien",
    "Wiesbaden", "Wolfsburg", "Wuppertal", "Würzburg", "Zürich",
]


# Ask OpenStreetMap only once, then use the saved answer
def load_tags(file_name: str, query: str) -> list[dict]:
    file = BORDER_DIR / file_name
    if not file.exists():
        answer = httpx.post(SERVER, data={"data": query}, headers={"User-Agent": "small-map-script/1.0"}, timeout=200)
        answer.raise_for_status()
        file.write_text(json.dumps(answer.json()["elements"], ensure_ascii=False), encoding="utf-8")
    return [element["tags"] for element in read_json(file)]


def find_kind(tags: dict) -> str:
    if tags.get("highway") == "bus_stop" or "railway" in tags:
        return "stop"
    return "street" if "highway" in tags else "area"


# Sort the names into streets, stops, areas and districts. A name that has two kinds counts as a street first
def sort_names(all_tags: list[dict], districts: list[str]) -> dict[str, list[str]]:
    # "Weiden" are also trees, so this district is in the list of towns, which need a word such as "in"
    known = {part.strip() for name in districts for part in name.split("/")} - {"Weiden"} | set(EXTRA_DISTRICTS)
    kinds: dict[str, set[str]] = {}
    for tags in all_tags:
        kinds.setdefault(tags["name"], set()).add(find_kind(tags))
    # Many people say "Militärring" and not "Militärringstraße"
    names = {"street": ["Hauptstraße", "Bahnhofstraße", "Militärring"], "stop": [], "area": list(EXTRA_AREAS), "district": sorted(known)}
    for name in sorted(kinds):
        words = re.findall(r"[^\W_]+", name)
        kind = next(kind for kind in names if kind in kinds[name])
        too_general = name in NORMAL_WORDS or len(re.sub(r"\W", "", name)) < 4 or len(words) > 6
        is_number = re.fullmatch(r"(?:Straße|Weg|Planstraße) ?[\dA-Z]+", name)
        not_useful = kind == "area" and (not USEFUL.search(name) or len(words) > 4 or re.search(r"\d|Hundefrei|^Wochenmarkt", name))
        if not (too_general or is_number or not_useful or name.removeprefix("Köln-") in known or name in names[kind]):
            names[kind].append(name)
    return names


# Names outside Köln. A word that is in the reports of Köln is probably a normal word, for example "Essen" or "Au"
def choose_other_names(names: set[str], known: set[str], report_words: Counter) -> list[str]:
    chosen = []
    for name in sorted(names):
        name = re.sub(r"\s*\(.*?\)|^(?:Bahnhof|Haltepunkt|Der|Die|Das) ", "", name).strip()
        words = re.findall(r"[^\W\d_]+", name)
        # "Großer Baum" or "Neues Haus" are names too, but in a message they are normal words
        is_normal = all(report_words[word.lower()] >= (2 if len(words) == 1 else 20) for word in words)
        is_normal = is_normal or (len(words) == 1 and STREET_ENDING.search(name))
        if 4 <= len(name) and 1 <= len(words) <= 4 and not re.search(r"\d", name) and not is_normal and name not in known | NORMAL_WORDS:
            chosen.append(name)
    return sorted(set(chosen))


def count_report_words() -> Counter:
    words = Counter()
    for report in read_lines(DATASET_DIR / "train.jsonl") + read_lines(DATASET_DIR / "train_more.jsonl"):
        words.update(set(re.findall(r"[^\W\d_]+", report["text"].lower())))
    return words


def main() -> None:
    districts = [feature["properties"]["name"] for feature in read_json(BORDER_DIR / "districts.json")["features"]]
    names = sort_names(load_tags("osm_names.json", QUERY), districts)
    known, report_words = {name for group in names.values() for name in group}, count_report_words()
    towns = {tags["name"] for tags in load_tags("osm_towns.json", TOWN_QUERY)}
    others = {tags["name"] for tags in load_tags("osm_places.json", OTHER_QUERY)}
    names["town"] = sorted({*choose_other_names(towns, known, report_words), *EXTRA_TOWNS})
    names["other"] = choose_other_names(others, known | set(names["town"]), report_words)
    NAMES_FILE.write_text(
        json.dumps(names, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n"
    )
    print({kind: len(items) for kind, items in names.items()}, f"{NAMES_FILE.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
