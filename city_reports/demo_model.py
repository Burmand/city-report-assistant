# Make the small category model for the online demo and compare it with the full model
# Start: python -m city_reports.demo_model
# The demo calculates in the browser of the visitor, so this file is public
# It contains only parts of words with up to 5 letters. Each part comes from at least two reports
import base64
import json
import re
import subprocess
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
from sklearn.pipeline import Pipeline

from city_reports.categories import merge_category
from city_reports.clean_text import clean_text
from city_reports.files import read_lines, write_json
from city_reports.prepare_dataset import MIN_WORDS, find_period, load_raw_reports
from city_reports.scoring import score_categories
from city_reports.settings import CATEGORY_MODEL_FILE, DATASET_DIR, RAW_DIR
from city_reports.simple_rules import find_danger, find_place

MODEL_FILE = Path("demo/model.json")
RESULT_FILE = Path("results/demo_model.json")
NODE_SCRIPT = Path(__file__).with_name("classify_in_node.mjs")


def make_small_model(model: Pipeline) -> dict:
    vectorizer, classifier = model[0], model[1]
    pieces = vectorizer.get_feature_names_out()
    # Parts with digits could belong to a phone or house number, so they stay out of the public file
    keep = np.array([re.search(r"\d", piece) is None for piece in pieces])
    weights = classifier.coef_[:, keep]
    # Round each weight to a whole number from -127 to 127. Then it needs one byte and not four
    step = float(np.abs(weights).max()) / 127
    small_weights = np.round(weights / step).astype(np.int8)
    return {
        "categories": [str(category) for category in classifier.classes_],
        "start_values": [round(float(value), 4) for value in classifier.intercept_],
        "weight_step": step,
        "pieces": [str(piece) for piece in pieces[keep]],
        "importance": [round(float(value), 3) for value in vectorizer.idf_[keep]],
        # The browser needs the weights of one piece next to each other
        "weights": base64.b64encode(small_weights.T.tobytes()).decode(),
    }


def save_small_model(model: Pipeline, path: Path) -> None:
    text = json.dumps(make_small_model(model), ensure_ascii=False, separators=(",", ":"))
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


# Ask the real JavaScript code of the demo
def classify_in_node(model_file: Path, texts: list[str]) -> list[dict]:
    answer = subprocess.run(
        ["node", str(NODE_SCRIPT), str(model_file)],
        input=json.dumps(texts), capture_output=True, encoding="utf-8", check=True, timeout=100,
    )
    return json.loads(answer.stdout)


# Visitors write very short messages. The dataset has none, so take them from the raw reports of the tuning period
def load_short_reports() -> dict[str, str]:
    reports = {}
    for report in load_raw_reports(RAW_DIR):
        text = clean_text(report["description"])
        is_tuning = find_period(datetime.fromisoformat(report["requested_datetime"]).date()) == "tune"
        if is_tuning and 2 <= len(text.split()) < MIN_WORDS:
            reports.setdefault(text, merge_category(report["service_code"]))
    return reports


# How often is the category right if the page is sure, and if it is unsure?
def score_sure_answers(correct: list[str], answers: list[dict]) -> dict:
    result = {}
    for name, sure in (("sure", True), ("unsure", False)):
        # The page says "unsure" below a score of 0.5
        right = [category == answer["category"] for category, answer in zip(correct, answers, strict=True)
                 if (answer["score"] >= 0.5) == sure]
        result[name] = {"reports": len(right), "accuracy": round(sum(right) / len(right), 3)}
    return result


def main() -> None:
    model = joblib.load(CATEGORY_MODEL_FILE)
    save_small_model(model, MODEL_FILE)

    # The tuning reports, because the test reports must not influence decisions about the demo
    reports = read_lines(DATASET_DIR / "tune.jsonl")
    texts = [report["text"] for report in reports]
    correct = [report["category"] for report in reports]
    full = [str(category) for category in model.predict(texts)]
    forms = classify_in_node(MODEL_FILE, texts)
    answers = [form["results"][0] for form in forms]
    small = [answer["category"] for answer in answers]

    short = load_short_reports()
    short_answers = [form["results"][0] for form in classify_in_node(MODEL_FILE, list(short))]

    result = {
        "reports": len(reports),
        "same_answer_as_full_model": round(sum(a == b for a, b in zip(full, small, strict=True)) / len(full), 3),
        "full_model": {name: score_categories(correct, full)[name] for name in ("accuracy", "macro_f1")},
        "demo_model": {name: score_categories(correct, small)[name] for name in ("accuracy", "macro_f1")},
        # Place and danger use the simple rules, written again in JavaScript
        "same_place_as_python": sum(find_place(text) == form["place"] for text, form in zip(texts, forms, strict=True)),
        "same_danger_as_python": sum(find_danger(text) == form["danger"] for text, form in zip(texts, forms, strict=True)),
        "all_lengths": score_sure_answers(correct, answers),
        "two_to_four_words": score_sure_answers(list(short.values()), short_answers),
    }
    print(result)
    write_json(RESULT_FILE, result)


if __name__ == "__main__":
    main()
