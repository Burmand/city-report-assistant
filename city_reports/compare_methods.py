# Compare TF-IDF and the language model on the same labelled test reports
# Start: python -m city_reports.compare_methods
# Run measure_simple_methods, run_llm and score_llm first
from pathlib import Path

from city_reports.files import read_json, read_lines, write_json
from city_reports.run_llm import load_finished, result_file
from city_reports.settings import DATA_DIR, FINAL_PROMPT, LABEL_DIR


# Is the category of TF-IDF right more often when the language model says the same?
def check_agreement(correct: list[str], tfidf: list[str], llm: list[str | None]) -> dict:
    groups = {"agree": [], "disagree": []}
    for right, first, second in zip(correct, tfidf, llm, strict=True):
        groups["agree" if first == second else "disagree"].append(first == right)
    return {
        name: {"reports": len(answers), "tfidf_accuracy": round(sum(answers) / len(answers), 3) if answers else None}
        for name, answers in groups.items()
    }


def main() -> None:
    reports = read_lines(LABEL_DIR / "test_reports.jsonl")
    labels = read_json(LABEL_DIR / "test_labels.json")
    tfidf = read_json(DATA_DIR / "predictions" / "tfidf_sample.json")
    llm = {answer["id"]: answer["category"] for answer in load_finished(result_file("test", FINAL_PROMPT))}

    ids = [report["id"] for report in reports]
    danger = [labels[id]["danger"] for id in ids]
    result = {
        "agreement": check_agreement(
            [report["category"] for report in reports], [tfidf[id] for id in ids], [llm[id] for id in ids]
        ),
        # A method that always says "no" is the simplest comparison for danger
        "danger_always_no_accuracy": round(danger.count("no") / len(danger), 3),
        "categories_changed_by_labeller": sum(labels[id]["category_changed"] for id in ids),
    }
    print(result)
    write_json(Path("results/comparison.json"), result)


if __name__ == "__main__":
    main()
