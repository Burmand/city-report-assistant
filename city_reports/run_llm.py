# Let the language model fill in the form for many reports
# Start: python -m city_reports.run_llm practice rules
# It saves after each report. Start the same command again to continue
import argparse
import hashlib
import json
import os
import time
from pathlib import Path

import httpx

from city_reports.files import read_lines
from city_reports.llm import ANSWER_SCHEMA, MODEL, OPTIONS, fill_form
from city_reports.prompts import PROMPTS
from city_reports.settings import DATA_DIR, FINAL_PROMPT, LABEL_DIR


# The file name contains a short code of the model, prompt, schema and options
# If one of them changes, a new file starts and old answers are never mixed with new ones
def result_file(set_name: str, prompt_name: str) -> Path:
    everything = json.dumps([MODEL, PROMPTS[prompt_name], ANSWER_SCHEMA, OPTIONS], sort_keys=True)
    code = hashlib.sha256(everything.encode()).hexdigest()[:8]
    return DATA_DIR / "predictions" / f"llm_{set_name}_{prompt_name}_{code}.jsonl"


# Read the finished answers. A half written last line is removed after a crash
def load_finished(path: Path) -> list[dict]:
    if not path.exists():
        return []
    finished = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            finished.append(json.loads(line))
        except json.JSONDecodeError:
            break
    lines = [json.dumps(answer, ensure_ascii=False) + "\n" for answer in finished]
    temporary = path.with_suffix(".tmp")
    temporary.write_text("".join(lines), encoding="utf-8")
    temporary.replace(path)
    return finished


def run(client: httpx.Client, reports: list[dict], instructions: str, path: Path) -> list[dict]:
    path.parent.mkdir(parents=True, exist_ok=True)
    finished = load_finished(path)
    finished_ids = {answer["id"] for answer in finished}
    open_reports = [report for report in reports if report["id"] not in finished_ids]

    if open_reports:
        # The first answer is slow because the model is loaded, so it is not measured
        fill_form(client, instructions, "Test")

    with path.open("a", encoding="utf-8") as file:
        for number, report in enumerate(open_reports, start=len(finished) + 1):
            start = time.perf_counter()
            form = fill_form(client, instructions, report["text"])
            seconds = round(time.perf_counter() - start, 2)
            answer = {"id": report["id"], "seconds": seconds, **form.model_dump()}
            file.write(json.dumps(answer, ensure_ascii=False) + "\n")
            file.flush()
            os.fsync(file.fileno())
            finished.append(answer)
            print(f"{number} of {len(reports)}: {seconds} s", flush=True)
    return finished


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("set_name", choices=["practice", "tune", "test"])
    parser.add_argument("prompt_name", choices=list(PROMPTS))
    arguments = parser.parse_args()

    # The test reports are only opened after one prompt was chosen on the tuning reports
    if arguments.set_name == "test" and arguments.prompt_name != FINAL_PROMPT:
        raise SystemExit("Choose the final prompt in settings.py first. Tuning on the test set is not allowed.")

    reports = read_lines(LABEL_DIR / f"{arguments.set_name}_reports.jsonl")
    path = result_file(arguments.set_name, arguments.prompt_name)
    with httpx.Client(timeout=300) as client:
        run(client, reports, PROMPTS[arguments.prompt_name], path)
    print(f"Finished: {path}")


if __name__ == "__main__":
    main()
