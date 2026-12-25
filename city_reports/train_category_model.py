# Train the category model for the app and save it
# Start: python -m city_reports.train_category_model
# The file stays outside the repository, because the model learned from real reports
# demo_model.py makes a smaller public file without digits for the online demo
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
