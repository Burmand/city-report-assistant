# Choose the reports that a person labels by hand
# Start: python -m city_reports.select_reports
import json
import random
from collections import defaultdict

from city_reports.files import read_lines
from city_reports.settings import DATASET_DIR, LABEL_DIR

SEED = 2026
# Practice reports come from the tuning period, so they may also be used to improve the prompt
# "tune" is only for the category, so nobody has to label it by hand
SAMPLES = [("practice", "tune", 2), ("tune", "tune", 5), ("test", "test", 12)]


# Take the same number of random reports from each category
# The order goes round by round through all categories, so a half finished set is still balanced
def select_reports(reports: list[dict], per_category: int, seed: int) -> list[dict]:
    generator = random.Random(seed)
    groups = defaultdict(list)
    for report in reports:
        groups[report["category"]].append(report)

    chosen = []
    for category in sorted(groups):
        if len(groups[category]) < per_category:
            raise ValueError(f"Only {len(groups[category])} reports in {category}")
        chosen.append(generator.sample(groups[category], per_category))

    selected = []
    for number in range(per_category):
        one_round = [reports_of_category[number] for reports_of_category in chosen]
        generator.shuffle(one_round)
        selected.extend(one_round)
    return selected


def main() -> None:
    LABEL_DIR.mkdir(parents=True, exist_ok=True)
    for name, period, per_category in SAMPLES:
        target = LABEL_DIR / f"{name}_reports.jsonl"
        # A new sample would not fit to labels that already exist
        if target.exists():
            print(f"{target} already exists and was not changed")
            continue
        selected = select_reports(read_lines(DATASET_DIR / f"{period}.jsonl"), per_category, SEED)
        lines = [json.dumps(report, ensure_ascii=False) + "\n" for report in selected]
        target.write_text("".join(lines), encoding="utf-8")
        print(f"{len(selected)} reports in {target}")


if __name__ == "__main__":
    main()
