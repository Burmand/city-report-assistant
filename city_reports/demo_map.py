# Make the map of Köln for the demo page: districts, the Rhine and one dot for each report
# Start: python -m city_reports.demo_map
# First load the coordinates: python -m city_reports.download_reports --positions
import json
import math
import random
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from city_reports.files import read_json, read_lines
from city_reports.settings import BORDER_DIR, DATASET_DIR, POSITION_DIR

MAP_FILE = Path("demo/map.json")
# Districts: city of Köln, licence Zero 2.0. River: OpenStreetMap, licence ODbL
DISTRICT_URL = "https://geoportal.stadt-koeln.de/arcgis/rest/services/basiskarten/kgg/MapServer/3/query?" + urllib.parse.urlencode(
    {"where": "1=1", "outFields": "name", "outSR": 4326, "f": "geojson", "maxAllowableOffset": 0.0001}
)
RIVER_URL = "https://overpass-api.de/api/interpreter?" + urllib.parse.urlencode(
    {"data": '[out:json][timeout:40];nwr["natural"="water"]["water"="river"](50.82,6.77,51.09,7.17);out geom;'}
)

# The middle of the map is close to the cathedral. One degree is not the same length in both directions
CENTRE_LAT, CENTRE_LONG = 50.94, 6.96
METRES_PER_LAT = 111_200
METRES_PER_LONG = METRES_PER_LAT * math.cos(math.radians(CENTRE_LAT))
# One step on the map is 20 metres
STEP = 20
# The map never shows the exact place: each dot is somewhere in a square of 100 metres around it
SQUARE = 100
# Only the Rhine. Small rivers and islands are noise on this map
MIN_RIVER_WIDTH = 100
MIN_ISLAND_AREA = 30_000
# These names are written on the map. The old town stands for the whole city centre
LABELS = {name: name for name in ["Chorweiler", "Ehrenfeld", "Lindenthal", "Rodenkirchen", "Mülheim", "Kalk", "Porz"]}
LABELS["Altstadt/Nord"] = "Innenstadt"

Point = tuple[float, float]


# Metres to the right and down from the middle
def to_metres(long: float, lat: float) -> Point:
    return (long - CENTRE_LONG) * METRES_PER_LONG, (CENTRE_LAT - lat) * METRES_PER_LAT


def is_inside(point: Point, ring: list[Point]) -> bool:
    x, y = point
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1], strict=True):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def find_area(ring: list[Point]) -> float:
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1], strict=True))) / 2


# A long shape has two sides, so its width is about the area divided by half of its border
def find_width(ring: list[Point]) -> float:
    return 2 * find_area(ring) / sum(map(math.dist, ring, ring[1:] + ring[:1]))


# Choose a random place in the square of 100 metres that contains the real place
def blur(point: Point, choose: random.Random) -> Point:
    return tuple((math.floor(value / SQUARE) + choose.random()) * SQUARE for value in point)


def load_file(url: str, file: Path) -> dict:
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(url, headers={"User-Agent": "small-map-script/1.0"})
        with urllib.request.urlopen(request, timeout=60) as response:
            file.write_bytes(response.read())
    return read_json(file)


def read_districts(data: dict) -> list[tuple[str, list[list[Point]]]]:
    districts = []
    for feature in data["features"]:
        shape = feature["geometry"]
        polygons = [shape["coordinates"]] if shape["type"] == "Polygon" else shape["coordinates"]
        rings = [[to_metres(*place) for place in polygon[0]] for polygon in polygons]
        districts.append((feature["properties"]["name"], rings))
    return sorted(districts)


# OpenStreetMap stores the bank of a river in several pieces. Put them together to closed rings
def join_pieces(pieces: list[list[Point]]) -> list[list[Point]]:
    rings, pieces = [], [list(piece) for piece in pieces]
    while pieces:
        ring = pieces.pop()
        while ring[0] != ring[-1]:
            for index, piece in enumerate(pieces):
                if ring[-1] in (piece[0], piece[-1]):
                    ring += (piece if piece[0] == ring[-1] else piece[::-1])[1:]
                    del pieces[index]
                    break
            else:
                break
        rings.append(ring)
    return rings


def read_river(data: dict) -> tuple[list[list[Point]], list[list[Point]]]:
    water, islands = [], []
    for element in data["elements"]:
        members = element.get("members", [{"role": "outer", "geometry": element.get("geometry")}])
        for role, target in (("outer", water), ("inner", islands)):
            pieces = [[to_metres(place["lon"], place["lat"]) for place in member["geometry"]]
                      for member in members if member["role"] == role and member.get("geometry")]
            target += join_pieces(pieces)
    return (
        [ring for ring in water if find_width(ring) > MIN_RIVER_WIDTH],
        [ring for ring in islands if find_area(ring) > MIN_ISLAND_AREA],
    )


def main() -> None:
    districts = read_districts(load_file(DISTRICT_URL, BORDER_DIR / "districts.json"))
    water, islands = read_river(load_file(RIVER_URL, BORDER_DIR / "river.json"))
    reports = [report for name in ("train", "tune", "test") for report in read_lines(DATASET_DIR / f"{name}.jsonl")]
    positions = {item["service_request_id"]: item for file in sorted(POSITION_DIR.glob("*.json")) for item in read_json(file)}
    categories = sorted({report["category"] for report in reports})

    corners = [point for _, rings in districts for ring in rings for point in ring]
    left, top = (min(values) for values in zip(*corners, strict=True))
    right, bottom = (max(values) for values in zip(*corners, strict=True))

    def to_steps(point: Point) -> tuple[int, int]:
        return round((point[0] - left) / STEP), round((point[1] - top) / STEP)

    # "M10 20 30 40Z": all corners as whole numbers, without repeated ones
    def write_path(rings: list[list[Point]]) -> str:
        path = ""
        for ring in rings:
            steps = [to_steps(point) for point in ring]
            steps = [step for step, before in zip(steps, [None, *steps]) if step != before]
            path += "M" + " ".join(f"{x} {y}" for x, y in steps) + "Z"
        return path

    # The same start value, so the file stays the same when the script runs again
    choose = random.Random(1)
    dots = [[] for _ in categories]
    counts = {name: Counter() for name, _ in districts}
    for report in reports:
        position = positions.get(report["id"])
        if not position or not position["lat"] or not position["long"]:
            continue
        point = to_metres(position["long"], position["lat"])
        # A few positions are wrong and outside of Köln
        name = next((name for name, rings in districts if any(is_inside(point, ring) for ring in rings)), None)
        if name is None:
            continue
        category = categories.index(report["category"])
        counts[name][category] += 1
        dots[category].append(to_steps(blur(point, choose)))

    result = {
        "size": to_steps((right, bottom)),
        "water": write_path(water),
        "islands": write_path(islands),
        "districts": [
            # The name, the shape and the number of reports in each category
            [name, write_path(rings), [counts[name][index] for index in range(len(categories))]]
            for name, rings in districts
        ],
        # The middle of the district
        "labels": [
            [LABELS[name], *to_steps(tuple((min(values) + max(values)) / 2 for values in zip(*rings[0], strict=True)))]
            for name, rings in districts
            if name in LABELS
        ],
        "categories": categories,
        # x and y of each dot, sorted, so the order says nothing about the time of a report
        "dots": [[value for dot in sorted(group) for value in dot] for group in dots],
    }
    MAP_FILE.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(f"{sum(map(len, dots))} dots, {len(districts)} districts, {len(water)} parts of the river, "
          f"{MAP_FILE.stat().st_size // 1024} KB, size {result['size']}")


if __name__ == "__main__":
    main()
