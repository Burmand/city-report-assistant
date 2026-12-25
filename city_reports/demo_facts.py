# Collect the public numbers for the demo page: the measured results
# Start: python -m city_reports.demo_facts
import json
from collections import Counter
from pathlib import Path

from city_reports.files import read_json, read_lines
from city_reports.settings import DATASET_DIR, RAW_DIR

FACTS_FILE = Path("demo/facts.json")


def read_all(folder: Path) -> list[dict]:
    return [item for file in sorted(folder.glob("*.json")) for item in read_json(file)]


def main() -> None:
    periods = {name: read_lines(DATASET_DIR / f"{name}.jsonl") for name in ("train", "tune", "test")}
    simple, llm = read_json(Path("results/simple_methods.json")), read_json(Path("results/llm_test_examples.json"))
    names = sorted(simple["all"]["tfidf"]["categories"])

    learned = Counter(report["category"] for report in periods["train"])
    facts = {
        "downloaded": len(read_all(RAW_DIR)),
        "usable": sum(map(len, periods.values())),
        "learned": len(periods["train"]),
        "tuned": len(periods["tune"]),
        "tested": simple["all"]["tfidf"]["reports"],
        "right": simple["all"]["tfidf"]["accuracy"],
        "always_most_frequent": simple["all"]["most_frequent"]["accuracy"],
        "compared": simple["sample"]["tfidf"]["reports"],
        "comparison": {
            "tfidf": simple["sample"]["tfidf"]["accuracy"],
            "language_model": llm["category"]["accuracy"],
            "always_most_frequent": simple["sample"]["most_frequent"]["accuracy"],
        },
        "categories": [
            {
                "name": name,
                "right": simple["all"]["tfidf"]["categories"][name]["recall"],
                "tested": simple["all"]["tfidf"]["categories"][name]["reports"],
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
