# Measure the two simple methods on the test period
# Start: python -m city_reports.measure_simple_methods
# The settings were chosen before, on the tuning period, by city_reports/tfidf.py
import time
from collections import Counter
from pathlib import Path

from city_reports.files import read_json, read_lines, write_json
from city_reports.scoring import score_categories
from city_reports.settings import DATA_DIR, DATASET_DIR, LABEL_DIR
from city_reports.tfidf import RESULT_FILE as TUNING_FILE
from city_reports.tfidf import build_model

RESULT_FILE = Path("results/simple_methods.json")


def main() -> None:
    train = read_lines(DATASET_DIR / "train.jsonl")
    # "sample" has the 204 reports that the language model gets too
    test_sets = {
        "all": read_lines(DATASET_DIR / "test.jsonl"),
        "sample": read_lines(LABEL_DIR / "test_reports.jsonl"),
    }
    train_categories = [report["category"] for report in train]
    most_frequent = Counter(train_categories).most_common(1)[0][0]

    # The tuning file is sorted, so the best settings come first
    best = read_json(TUNING_FILE)[0]
    settings = {name: best[name] for name in ("text_parts", "alpha", "class_weight")}
    model = build_model(**settings)
    model.fit([report["text"] for report in train], train_categories)

    results = {"tfidf_settings": settings}
    for set_name, reports in test_sets.items():
        correct = [report["category"] for report in reports]
        start = time.perf_counter()
        predicted = [str(category) for category in model.predict([report["text"] for report in reports])]
        seconds = time.perf_counter() - start

        results[set_name] = {
            "most_frequent": score_categories(correct, [most_frequent] * len(reports)),
            "tfidf": {
                **score_categories(correct, predicted),
                "seconds_per_report": round(seconds / len(reports), 5),
            },
        }
        # Single answers stay outside the repository, next to the texts
        write_json(
            DATA_DIR / "predictions" / f"tfidf_{set_name}.json",
            {report["id"]: category for report, category in zip(reports, predicted)},
        )
        for method, scores in results[set_name].items():
            print(f"{set_name:8}{method:15} accuracy {scores['accuracy']:.3f}  macro F1 {scores['macro_f1']:.3f}")

    write_json(RESULT_FILE, results)


if __name__ == "__main__":
    main()
