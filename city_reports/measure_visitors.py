# What does the demo answer if someone just tries it? 120 short messages, written by a language model that did not see the code
# Start: python -m city_reports.measure_visitors
# Each message has all answers that are fine: "-" is "no fitting topic", "?" is "unsure", an empty place is null
import re
from pathlib import Path

from city_reports.browser_code import NO_TOPIC, classify_in_node
from city_reports.demo_model import MESSAGE_DIR
from city_reports.files import read_lines, write_json

RESULT_FILE = Path("results/visitors.json")
SMALL_WORDS = set("der die das den dem am an im in auf vor bei vom beim vorm zum zur".split())


# "vor der Mensa" and "Mensa" are the same place
def important_words(place: str | None) -> list[str]:
    return [word for word in re.findall(r"\w+", (place or "").lower()) if word not in SMALL_WORDS]


def compare(message: dict, form: dict) -> dict:
    category = form["results"][0]["category"]
    topic = "-" if category == NO_TOPIC else category
    return {
        "topic": topic in message["topic"] if form["sure"] else "?" in message["topic"],
        "sure_but_wrong": form["sure"] and topic not in message["topic"],
        "place": important_words(form["place"]) in [important_words(place) for place in message["place"]],
        "danger": message["danger"] in ("either", form["danger"]),
    }


def measure() -> dict:
    messages = read_lines(MESSAGE_DIR / "visitors.jsonl")
    answers = [compare(message, form) for message, form in zip(messages, classify_in_node([m["text"] for m in messages]), strict=True)]
    return {
        "messages": len(answers),
        "all_three_right": sum(answer["topic"] and answer["place"] and answer["danger"] for answer in answers),
        **{name: sum(answer[name] for answer in answers) for name in ("topic", "sure_but_wrong", "place", "danger")},
    }


if __name__ == "__main__":
    result = measure()
    print(result)
    write_json(RESULT_FILE, result)
