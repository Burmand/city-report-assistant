# Measure the online demo: the real JavaScript code of the page answers all texts
# Start: python -m city_reports.measure_demo tune, or final
# "final" uses texts that the demo did not learn from. It is only for the finished version
import argparse
import json
from pathlib import Path

import joblib

from city_reports.browser_code import NO_TOPIC, classify_in_node
from city_reports.demo_model import MESSAGE_DIR
from city_reports.files import read_json, read_lines, write_json
from city_reports.scoring import score_categories, score_danger, score_places
from city_reports.settings import CATEGORY_MODEL_FILE, DATASET_DIR, LABEL_DIR
from city_reports.simple_rules import find_danger, find_place
from city_reports.suggest import make_suggestion

REPORT_SETS = {"tune": ["tune", "tune_more"], "final": ["test", "new_test", "last_test"]}
MESSAGE_SETS = {"tune": "tune.jsonl", "final": "final.jsonl"}


# A short message such as "Ampel kaputt" can also be a learning text. Then a right answer proves nothing
def leave_out_learned(messages: list[dict]) -> list[dict]:
    learned = {
        " ".join(message["text"].lower().split())
        for name in ("learn_topics.jsonl", "learn_no_topic.jsonl", "learn_danger.jsonl") for message in read_lines(MESSAGE_DIR / name)
    }
    return [message for message in messages if " ".join(message["text"].lower().split()) not in learned]


# The best answer of each form, and whether the page fills it in
def best_answers(forms: list[dict]) -> list[dict]:
    return [{"category": form["results"][0]["category"], "sure": form["sure"]} for form in forms]


def share(answers: list[bool]) -> float | None:
    return round(sum(answers) / len(answers), 3) if answers else None


# How often is the category right if the page is sure, and if it is unsure?
def score_sure_answers(correct: list[str], best: list[dict]) -> dict:
    result = {}
    for name, sure in (("sure", True), ("unsure", False)):
        right = [category == answer["category"] for category, answer in zip(correct, best, strict=True)
                 if answer["sure"] == sure]
        result[name] = {"reports": len(right), "accuracy": share(right)}
    return result


# Messages of visitors: some fit two topics, and some fit no topic
def score_messages(messages: list[dict], best: list[dict]) -> dict:
    pairs = list(zip(messages, best, strict=True))
    with_topic = [(answer, [message["topic"], *message["also_ok"]]) for message, answer in pairs if message["topic"]]
    without_topic = [answer for message, answer in pairs if not message["topic"]]
    return {
        "with_topic": len(with_topic),
        "right": share([answer["category"] in accepted for answer, accepted in with_topic]),
        "sure_but_wrong": share(
            [answer["sure"] and answer["category"] not in accepted for answer, accepted in with_topic]
        ),
        "without_topic": len(without_topic),
        "no_topic_recognised": share([answer["category"] == NO_TOPIC for answer in without_topic]),
        "sure_of_a_wrong_topic": share(
            [answer["sure"] and answer["category"] != NO_TOPIC for answer in without_topic]
        ),
    }


# My labelling rules only count places with a name, so "vor der Mensa" is no answer here
def place_with_name(form: dict) -> str | None:
    return form["place"] if form["placeHasName"] else None


# Place and danger, with the first simple rules for comparison
def score_rules(texts: list[str], labels: list[dict], forms: list[dict]) -> dict:
    places, dangers = [label["place"] for label in labels], [label["danger"] for label in labels]
    return {
        "place": {
            "first_rules": score_places(places, [find_place(text) for text in texts]),
            "demo": score_places(places, [place_with_name(form) for form in forms]),
            # How often does the page show a place without a name, for texts with and without a labelled place?
            "without_name": {
                "with_place": sum(bool(form["place"]) and not form["placeHasName"] for form, place in zip(forms, places) if place),
                "without_place": sum(bool(form["place"]) and not form["placeHasName"] for form, place in zip(forms, places) if not place),
            },
        },
        "danger": {
            "first_rules": score_danger(dangers, [find_danger(text) for text in texts]),
            "demo": score_danger(dangers, [form["danger"] for form in forms]),
        },
    }


# The app has a third answer for the danger, "not clear". What would it save without a check by a person?
def score_app(correct: list[str], labels: list[dict], forms: list[dict]) -> dict:
    suggestions = [make_suggestion(form) for form in forms]
    clear = [item for item in zip(suggestions, correct, labels, strict=True) if not item[0].check]
    return {
        "danger": score_danger([label["danger"] for label in labels], [suggestion.danger for suggestion in suggestions]),
        "nothing_to_check": {
            "reports": len(clear),
            "category_right": sum(suggestion.category == category for suggestion, category, _ in clear),
            "place": score_places([label["place"] for *_, label in clear], [suggestion.place for suggestion, *_ in clear]),
            "dangerous": sum(label["danger"] == "yes" for *_, label in clear),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("set_name", choices=["tune", "final"])
    set_name = parser.parse_args().set_name

    first_model = joblib.load(CATEGORY_MODEL_FILE)
    result = {}
    sets = {name: read_lines(DATASET_DIR / f"{name}.jsonl") for name in REPORT_SETS[set_name]}
    # All reports of these months together
    sets["all"] = [report for reports in sets.values() for report in reports]
    if set_name == "final":
        # The 204 reports with the same number from each category, that the language model got too
        sets["sample"] = read_lines(LABEL_DIR / "test_reports.jsonl")
        # 400 random reports from the last test, for place and danger
        sets["last_sample"] = read_lines(LABEL_DIR / "last_reports.jsonl")
    for name, reports in sets.items():
        texts, correct = [report["text"] for report in reports], [report["category"] for report in reports]
        forms = classify_in_node(texts)
        best = best_answers(forms)
        first_two = [[answer["category"] for answer in form["results"][:2]] for form in forms]
        result[name] = {
            "first_model": score_categories(correct, [str(category) for category in first_model.predict(texts)]),
            "demo": score_categories(correct, [answer["category"] for answer in best]),
            **score_sure_answers(correct, best),
            "right_in_first_two": share([category in two for category, two in zip(correct, first_two, strict=True)]),
        }
        for method in ("first_model", "demo"):
            print(f"{name:13}{method:13}accuracy {result[name][method]['accuracy']:.3f}  macro F1 {result[name][method]['macro_f1']:.3f}")

    all_messages = read_lines(MESSAGE_DIR / MESSAGE_SETS[set_name])
    messages = leave_out_learned(all_messages)
    texts = [message["text"] for message in messages]
    forms = classify_in_node(texts)
    first = [{"category": first_model.classes_[row.argmax()], "sure": row.max() >= 0.5} for row in first_model.predict_proba(texts)]
    result["messages"] = {
        "left_out": len(all_messages) - len(messages),
        "first_model": score_messages(messages, first),
        "demo": score_messages(messages, best_answers(forms)),
        **score_rules(texts, messages, forms),
    }
    if set_name == "final":
        # Place and danger: the 204 reports were labelled by hand, the 400 by a language model with the same rules
        for name, file in (("sample", "test_labels.json"), ("last_sample", "last_labels.json")):
            all_labels, texts = read_json(LABEL_DIR / file), [report["text"] for report in sets[name]]
            labels, forms = [all_labels[report["id"]] for report in sets[name]], classify_in_node(texts)
            result[name] |= score_rules(texts, labels, forms)
            result[name]["app"] = score_app([report["category"] for report in sets[name]], labels, forms)
    print(json.dumps({key: result[key] for key in ("messages",)}, ensure_ascii=False, indent=1))
    write_json(Path(f"results/demo_{set_name}.json"), result)


if __name__ == "__main__":
    main()
