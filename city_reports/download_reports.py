# Download reports from the open "Sag's uns" API of the city of Köln
# Start: python -m city_reports.download_reports
import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import httpx

from city_reports.settings import LAST_PERIODS, LAST_RAW_DIR, MORE_PERIODS, MORE_RAW_DIR, PERIODS, POSITION_DIR, RAW_DIR

API_URL = "https://sags-uns.stadt-koeln.de/georeport/v2/requests.json"
PARALLEL_REQUESTS = 2
PAUSE_SECONDS = 0.5
MAX_ATTEMPTS = 5

# Photos, replies of the city and the title are not saved
# The title contains the category, so it would give away the answer
KEPT_FIELDS = [
    "service_request_id",
    "description",
    "service_code",
    "service_name",
    "address_string",
    "requested_datetime",
]
# Only for the map of the demo. These files have no text
POSITION_FIELDS = ["service_request_id", "lat", "long"]


# List the days to download, for example every 11th day of the training period
def sample_days(periods: list[tuple] = PERIODS) -> list[date]:
    days = []
    for _, first_day, last_day, step in periods:
        day = first_day
        while day <= last_day:
            days.append(day)
            day += timedelta(days=step)
    return days


# Load one page and try again with a longer pause if the server fails
def fetch_page(client: httpx.Client, day: date, page: int, pause: float) -> list[dict]:
    parameters = {
        "start_date": f"{day}T00:00:00Z",
        "end_date": f"{day}T23:59:59Z",
        "page": page,
    }
    for attempt in range(1, MAX_ATTEMPTS + 1):
        time.sleep(pause)
        try:
            response = client.get(API_URL, params=parameters)
            response.raise_for_status()
            reports = response.json()
            if not isinstance(reports, list):
                raise ValueError("The API did not return a list")
            return reports
        except (httpx.HTTPError, ValueError) as error:
            if attempt == MAX_ATTEMPTS:
                raise
            print(f"{day} page {page}: {error!r}, attempt {attempt} failed")
            time.sleep(pause * 2**attempt)
    raise RuntimeError("unreachable")


# Load all pages of one day. Page numbers start at 0 and an empty page is the end
def fetch_day(client: httpx.Client, day: date, pause: float, fields: list[str] = KEPT_FIELDS) -> list[dict]:
    reports = {}
    page = 0
    while True:
        page_reports = fetch_page(client, day, page, pause)
        if not page_reports:
            return list(reports.values())
        for report in page_reports:
            # The ID as key removes reports that appear on two pages
            reports[report["service_request_id"]] = {
                field: report.get(field) for field in fields
            }
        page += 1


# Save one day. A day that already has a file is skipped, so the script can continue later
def download_day(
    client: httpx.Client, day: date, raw_dir: Path, pause: float, fields: list[str] = KEPT_FIELDS
) -> int:
    target = raw_dir / f"{day}.json"
    if target.exists():
        return len(json.loads(target.read_text(encoding="utf-8")))

    reports = fetch_day(client, day, pause, fields)

    # Write to a temporary file first, so a stopped run never leaves half a day behind
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(reports, ensure_ascii=False, indent=1), encoding="utf-8")
    temporary.replace(target)
    return len(reports)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--positions", action="store_true", help="load only the coordinates, for the map")
    parser.add_argument("--more", action="store_true", help="load the other days too, for the demo (about 20 minutes)")
    parser.add_argument("--last", action="store_true", help="load the days since April 2026 that are left, for the last test")
    arguments = parser.parse_args()
    fields, target_dir = (POSITION_FIELDS, POSITION_DIR) if arguments.positions else (KEPT_FIELDS, RAW_DIR)
    days = sample_days()
    if arguments.more:
        target_dir = MORE_RAW_DIR
        # The days of the first download are already there
        days = [day for day in sample_days(MORE_PERIODS) if day not in days]
    if arguments.last:
        target_dir = LAST_RAW_DIR
        used = {*days, *sample_days(MORE_PERIODS)}
        days = [day for day in sample_days(LAST_PERIODS) if day not in used]

    target_dir.mkdir(parents=True, exist_ok=True)
    total = 0
    failed = []

    with httpx.Client(timeout=30) as client, ThreadPoolExecutor(PARALLEL_REQUESTS) as pool:
        jobs = {
            day: pool.submit(download_day, client, day, target_dir, PAUSE_SECONDS, fields) for day in days
        }
        for number, (day, job) in enumerate(jobs.items(), start=1):
            try:
                total += job.result()
            except (httpx.HTTPError, ValueError) as error:
                failed.append(day)
                print(f"{day} failed: {error!r}")
            if number % 10 == 0:
                print(f"{number} of {len(days)} days, {total} reports", flush=True)

    print(f"Finished: {total} reports from {len(days) - len(failed)} days in {target_dir}")
    if failed:
        raise SystemExit(f"{len(failed)} days failed. Start the script again to load only these.")


if __name__ == "__main__":
    main()
