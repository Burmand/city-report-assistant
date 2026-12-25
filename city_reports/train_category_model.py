# Train the first category model and save it. It is only needed to repeat the comparison
# Start: python -m city_reports.train_category_model
# The file stays outside the repository, because the model learned from real reports
# The app and the online demo use the better model of demo_model.py
from pathlib import Path

import joblib

from city_reports.files import read_json, read_lines
from city_reports.settings import CATEGORY_MODEL_FILE, DATASET_DIR
from city_reports.tfidf import RESULT_FILE as TUNING_FILE
from city_reports.tfidf import build_model


def train_and_save(reports: list[dict], settings: dict, path: Path) -> None:
    model = build_model(**settings)
    model.fit([report["text"] for report in reports], [report["category"] for report in reports])
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)


def main() -> None:
    # The tuning file is sorted, so the best settings come first
    best = read_json(TUNING_FILE)[0]
    settings = {name: best[name] for name in ("text_parts", "alpha", "class_weight")}
    # The same training reports as in the evaluation, so the measured scores fit this model
    train_and_save(read_lines(DATASET_DIR / "train.jsonl"), settings, CATEGORY_MODEL_FILE)
    print(f"Saved: {CATEGORY_MODEL_FILE}")


if __name__ == "__main__":
    main()
