# Compare TF-IDF and the language model on the same reports
# Start: python -m city_reports.compare_methods test
# Run train_category_model and run_llm first
import argparse
from collections import Counter
from pathlib import Path

import joblib

from city_reports.files import read_json, read_lines, write_json
from city_reports.llm import Form
from city_reports.run_llm import load_finished, result_file
from city_reports.scoring import compare_places, score_categories
from city_reports.settings import CATEGORY_MODEL_FILE, DATASET_DIR, FINAL_PROMPT, LABEL_DIR
from city_reports.similar_reports import SimilarReports


# Is the category of TF-IDF right more often when the language model says the same?
def check_agreement(correct: list[str], tfidf: list[str], llm: list[str | None]) -> dict:
    groups = {"agree": [], "disagree": []}
    for right, first, second in zip(correct, tfidf, llm, strict=True):
        groups["agree" if first == second else "disagree"].append(first == right)
    return {
        name: {"reports": len(answers), "tfidf_accuracy": round(sum(answers) / len(answers), 3) if answers else None}
        for name, answers in groups.items()
    }


# The first app took the category from TF-IDF, and place and danger from the language model
def reasons_to_check(category: str, form: Form) -> list[str]:
    check = list(form.problems)
    # On the tuning reports the category was right much more often when both methods agreed
    if form.category is not None and form.category != category:
        check.append("category not sure")
    if form.danger == "yes":
        check.append("possible danger")
    elif form.danger == "not clear":
        check.append("danger not clear")
    return check


# How good are the reports where the first app found nothing to check?
def check_clear_reports(correct: list[str], labels: list[dict], tfidf: list[str], forms: list[Form]) -> dict:
    clear = [
        (first == right, label["danger"], compare_places(label["place"], form.place))
        for right, label, first, form in zip(correct, labels, tfidf, forms, strict=True)
        if not reasons_to_check(first, form)
    ]
    return {
        "reports": len(clear),
        "category_right": sum(is_right for is_right, _, _ in clear),
        "danger_missed": sum(danger == "yes" for _, danger, _ in clear),
        "place": dict(Counter(place for _, _, place in clear)),
    }


# TF-IDF could simply remember a text that someone sent again in the test period
def check_nearly_same_texts(similarity: list[float], correct: list[str], tfidf: list[str], limit: float = 0.9) -> dict:
    new = [i for i, value in enumerate(similarity) if value < limit]
    scores = score_categories([correct[i] for i in new], [tfidf[i] for i in new])
    return {
        "nearly_same_as_training": len(similarity) - len(new),
        "tfidf_macro_f1_without_them": scores["macro_f1"],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("set_name", choices=["tune", "test"])
    set_name = parser.parse_args().set_name

    model = joblib.load(CATEGORY_MODEL_FILE)
    similar_reports = SimilarReports(read_lines(DATASET_DIR / "train.jsonl"))

    # The balanced reports that both methods got
    reports = read_lines(LABEL_DIR / f"{set_name}_reports.jsonl")
    correct = [report["category"] for report in reports]
    tfidf = [str(category) for category in model.predict([report["text"] for report in reports])]
    answers = {answer["id"]: answer for answer in load_finished(result_file(set_name, FINAL_PROMPT))}
    forms = [Form(**{name: answers[report["id"]][name] for name in Form.model_fields}) for report in reports]
    scores = score_categories(correct, tfidf)
    result = {
        "tfidf": {"accuracy": scores["accuracy"], "macro_f1": scores["macro_f1"]},
        "agreement": check_agreement(correct, tfidf, [form.category for form in forms]),
    }

    # Place and danger are only labelled in the test reports
    if set_name == "test":
        saved_labels = read_json(LABEL_DIR / "test_labels.json")
        labels = [saved_labels[report["id"]] for report in reports]
        result["clear_reports"] = check_clear_reports(correct, labels, tfidf, forms)
        # A method that always says "no" is the simplest comparison for danger
        always_no = sum(label["danger"] == "no" for label in labels) / len(labels)
        result["danger_always_no_accuracy"] = round(always_no, 3)
        result["categories_changed_by_labeller"] = sum(label["category_changed"] for label in labels)

        all_reports = read_lines(DATASET_DIR / "test.jsonl")
        result["all_test_reports"] = check_nearly_same_texts(
            similar_reports.highest_similarity([report["text"] for report in all_reports]),
            [report["category"] for report in all_reports],
            [str(category) for category in model.predict([report["text"] for report in all_reports])],
        )
    print(result)
    write_json(Path(f"results/comparison_{set_name}.json"), result)


if __name__ == "__main__":
    main()
