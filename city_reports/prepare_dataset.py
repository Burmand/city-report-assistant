# Clean the downloaded reports, merge the categories and split them by time
# Start: python -m city_reports.prepare_dataset
import json
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from city_reports.categories import MERGED_CATEGORIES, merge_category
from city_reports.clean_text import clean_text
from city_reports.settings import DATASET_DIR, LAST_PERIODS, LAST_RAW_DIR, MORE_PERIODS, MORE_RAW_DIR, PERIODS, RAW_DIR

MIN_WORDS = 5
# Visitors of the demo write short messages, so its model also learns from short reports
MIN_WORDS_DEMO = 2


# Decide by the date of the report whether it is used to learn, to tune or to test
def find_period(day: date, periods: list[tuple] = PERIODS) -> str:
    for name, first_day, last_day, _ in periods:
        if first_day <= day <= last_day:
            return name
    raise ValueError(f"{day} is in no period")


def load_raw_reports(raw_dir: Path) -> list[dict]:
    reports = []
    for file in sorted(raw_dir.glob("*.json")):
        reports.extend(json.loads(file.read_text(encoding="utf-8")))
    return reports


# Return the finished reports for each period and count why reports were left out
def prepare_reports(raw_reports: list[dict]) -> tuple[dict[str, list[dict]], Counter]:
    periods = {name: [] for name, *_ in PERIODS}
    left_out = Counter()
    seen_ids = set()
    seen_texts = set()

    # The oldest report comes first, so a repeated text stays only in the earliest period
    for report in sorted(raw_reports, key=lambda item: datetime.fromisoformat(item["requested_datetime"])):
        text = clean_text(report["description"])
        text_key = make_key(text)

        if report["service_request_id"] in seen_ids:
            left_out["same ID"] += 1
        elif len(text.split()) < MIN_WORDS:
            left_out[f"fewer than {MIN_WORDS} words"] += 1
        elif text_key in seen_texts:
            left_out["same text"] += 1
        else:
            reported_at = datetime.fromisoformat(report["requested_datetime"])
            periods[find_period(reported_at.date())].append(
                {
                    "id": report["service_request_id"],
                    "reported_at": report["requested_datetime"],
                    "text": text,
                    "category": merge_category(report["service_code"]),
                    "city_category": report["service_name"],
                    "address": report["address_string"],
                }
            )
            seen_texts.add(text_key)
        seen_ids.add(report["service_request_id"])

    return periods, left_out


def make_key(text: str) -> str:
    return " ".join(text.lower().split())


# The additional reports for the demo. A text that is already in "known" is left out
def prepare_more_reports(
    raw_reports: list[dict], known: dict[str, list[dict]], more_periods: list[tuple] = MORE_PERIODS
) -> dict[str, list[dict]]:
    more = {name: [] for name, *_ in more_periods}
    seen_texts = {make_key(report["text"]) for reports in known.values() for report in reports}
    # The newest report comes first, so a repeated text stays in the test and never in the training
    for report in sorted(raw_reports, key=lambda item: datetime.fromisoformat(item["requested_datetime"]), reverse=True):
        text = clean_text(report["description"])
        name = find_period(datetime.fromisoformat(report["requested_datetime"]).date(), more_periods)
        if len(text.split()) < (MIN_WORDS_DEMO if name == "train_more" else MIN_WORDS) or make_key(text) in seen_texts:
            continue
        seen_texts.add(make_key(text))
        more[name].append({"id": report["service_request_id"], "text": text, "category": merge_category(report["service_code"])})
    return more


def save_reports(name: str, reports: list[dict]) -> None:
    lines = [json.dumps(report, ensure_ascii=False) + "\n" for report in reports]
    (DATASET_DIR / f"{name}.jsonl").write_text("".join(lines), encoding="utf-8")


def main() -> None:
    raw_reports = load_raw_reports(RAW_DIR)
    periods, left_out = prepare_reports(raw_reports)

    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    for name, reports in periods.items():
        save_reports(name, reports)
    if MORE_RAW_DIR.exists():
        # The short reports of the first download belong to the additional training reports
        short = [report for report in raw_reports if report["requested_datetime"] < "2026"]
        more = prepare_more_reports(load_raw_reports(MORE_RAW_DIR) + short, periods)
        for name, reports in more.items():
            save_reports(name, reports)
            print(f"{name}: {len(reports)} reports")
        if LAST_RAW_DIR.exists():
            # The API uses another time zone, so the last day ends at 1 a.m. of the next day in Köln
            last_day = str(LAST_PERIODS[-1][2])
            raw_last = [report for report in load_raw_reports(LAST_RAW_DIR) if report["requested_datetime"][:10] <= last_day]
            last = prepare_more_reports(raw_last, periods | more, LAST_PERIODS)["last_test"]
            save_reports("last_test", last)
            print(f"last_test: {len(last)} reports")

    # Print only numbers, never texts
    print(f"Downloaded: {len(raw_reports)}")
    print(f"Left out: {dict(left_out)}")
    counts = {name: Counter(report["category"] for report in reports) for name, reports in periods.items()}
    print(f"{'Category':32}" + "".join(f"{name:>8}" for name in counts))
    for category in MERGED_CATEGORIES:
        print(f"{category:32}" + "".join(f"{count[category]:8}" for count in counts.values()))
    print(f"{'Total':32}" + "".join(f"{count.total():8}" for count in counts.values()))


if __name__ == "__main__":
    main()
