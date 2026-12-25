# Collect the public numbers for the demo page: the measured results
# Start: python -m city_reports.demo_facts
import json
from collections import Counter
from pathlib import Path

from city_reports.demo_model import LEARNING_SETS
from city_reports.files import read_json, read_lines
from city_reports.settings import DATASET_DIR, LAST_RAW_DIR, MORE_RAW_DIR, RAW_DIR

FACTS_FILE = Path("demo/facts.json")


def read_all(folder: Path) -> list[dict]:
    return [item for file in sorted(folder.glob("*.json")) for item in read_json(file)]


def main() -> None:
    reports = [report for name in LEARNING_SETS for report in read_lines(DATASET_DIR / f"{name}.jsonl")]
    demo, llm = read_json(Path("results/demo_final.json")), read_json(Path("results/llm_test_examples.json"))
    scores = demo["all"]["demo"]
    names = sorted(scores["categories"])

    learned = Counter(report["category"] for report in reports)
    facts = {
        "downloaded": sum(len(read_all(folder)) for folder in (RAW_DIR, MORE_RAW_DIR, LAST_RAW_DIR)),
        "learned": len(reports),
        "tested": scores["reports"],
        "right": scores["accuracy"],
        "compared": demo["sample"]["demo"]["reports"],
        "comparison": {
            "demo": demo["sample"]["demo"]["accuracy"],
            "language_model": llm["category"]["accuracy"],
        },
        "categories": [
            {
                "name": name,
                "right": scores["categories"][name]["recall"],
                "tested": scores["categories"][name]["reports"],
                "learned": learned[name],
            }
            for name in names
        ],
    }
    FACTS_FILE.write_text(
        json.dumps(facts, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n"
    )
    print(facts)


if __name__ == "__main__":
    main()
