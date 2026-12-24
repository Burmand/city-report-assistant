# Score a finished run of the language model
# Start: python -m city_reports.score_llm practice rules
import argparse
from collections import Counter
from pathlib import Path
from statistics import median

from city_reports.files import read_json, read_lines, write_json
from city_reports.prompts import PROMPTS
from city_reports.run_llm import load_finished, result_file
from city_reports.scoring import score_categories, score_danger, score_places
from city_reports.settings import LABEL_DIR


def score_run(reports: list[dict], labels: dict, answers: list[dict]) -> dict:
    by_id = {answer["id"]: answer for answer in answers}
    missing = [report["id"] for report in reports if report["id"] not in by_id]
    if missing:
        raise ValueError(f"The run is not finished, {len(missing)} answers are missing")

    ordered = [by_id[report["id"]] for report in reports]
    scores = {
        # A missing category counts as wrong
        "category": score_categories(
            [report["category"] for report in reports],
            [answer["category"] or "no answer" for answer in ordered],
        ),
        "median_seconds": round(median(answer["seconds"] for answer in answers), 1),
        "problems": dict(Counter(problem for answer in answers for problem in answer["problems"])),
    }
    labelled = [report["id"] for report in reports if report["id"] in labels]
    if labelled:
        scores["place"] = score_places(
            [labels[id]["place"] for id in labelled], [by_id[id]["place"] for id in labelled]
        )
        # How often the text has a place, but our check removed the answer of the model
        scores["place"]["missed_because_removed"] = sum(
            labels[id]["place"] is not None and "place not in text" in by_id[id]["problems"] for id in labelled
        )
        scores["danger"] = score_danger(
            [labels[id]["danger"] for id in labelled], [by_id[id]["danger"] for id in labelled]
        )
    return scores


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("set_name", choices=["practice", "tune", "test"])
    parser.add_argument("prompt_name", choices=list(PROMPTS))
    arguments = parser.parse_args()

    scores = score_run(
        read_lines(LABEL_DIR / f"{arguments.set_name}_reports.jsonl"),
        read_json(LABEL_DIR / f"{arguments.set_name}_labels.json", default={}),
        load_finished(result_file(arguments.set_name, arguments.prompt_name)),
    )
    category = scores["category"]
    print(f"category: accuracy {category['accuracy']}, macro F1 {category['macro_f1']}")
    for name in ["place", "danger", "median_seconds", "problems"]:
        print(f"{name}: {scores.get(name)}")
    write_json(Path(f"results/llm_{arguments.set_name}_{arguments.prompt_name}.json"), scores)


if __name__ == "__main__":
    main()
