# Train the category model for the app and the online demo and make the small public file
# Start: python -m city_reports.demo_model, or with --for-tuning
# It learns from all days of January 2024 to March 2026, from invented short messages in demo_messages and
# from messages that building_blocks.py puts together
# The settings were chosen with the tuning reports and with demo_messages/tune.jsonl. For that, the model must not
# know the tuning reports (--for-tuning). The finished model learns from them too, because more reports help
# The demo calculates in the browser of the visitor, so the file is public
# It contains only parts of words with up to 5 letters. Each part comes from at least eight texts
import argparse
import base64
import json
import random
import re
import subprocess
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from city_reports.browser_code import MODEL_FILE, NO_TOPIC
from city_reports.building_blocks import make_messages
from city_reports.files import read_lines
from city_reports.settings import DATASET_DIR, DEMO_MODEL_FILE, LEARNING_SETS

MESSAGE_DIR = Path("demo_messages")
TEST_FILES = ["tune.jsonl", "final.jsonl", "visitors.jsonl"]

MIN_TEXTS = 8
ALPHA = 0.3
# There are far fewer invented messages than real reports, so each one counts as much as two reports. Real reports always have
# a topic, so messages without one count as much as five. The building blocks count as much as three, otherwise "Weg kaputt" goes wrong
TOPIC_WEIGHT = 2
NO_TOPIC_WEIGHT = 5
BLOCK_WEIGHT = 3
# A short part of a report often misses the important word, so it counts only a quarter
PART_WEIGHT = 0.25
PART_WORDS = (2, 8)
# 0 would treat all reports the same, 1 would give each category the same total weight. 0.5 is the square root
BALANCE = 0.5


# Words such as "bei uns" or "vor unserem Haus" are typical for messages without a topic, but they say nothing
# about it. So each invented message is used a second time with one of these additions, in both groups
FRAMES = [
    "Hallo, {} Danke!", "Guten Tag, {} Vielen Dank im Voraus.", "Sehr geehrte Damen und Herren, {} Mit freundlichen Grüßen",
    "Hallo, bei uns in der Straße: {}", "{} Direkt vor unserem Haus.", "{} Vor meiner Haustür.", "{} Bei uns um die Ecke.",
    "{} Am Hauptbahnhof.", "{} Am Bahnhof.", "{} In der Bahnhofstraße.", "{} In der Hauptstraße 12.", "{} Am Marktplatz.",
    "{} In der Einbahnstraße.", "{} Auf dem Neumarkt.", "{} In Bayreuth.", "{} In Nürnberg am Hauptmarkt.", "{} In München.",
    "Ich möchte etwas melden: {}", "Können Sie bitte helfen? {}", "{} Können Sie sich bitte darum kümmern?", "{} Wer ist dafür zuständig?",
    "Schon wieder: {}", "{} Und das seit Wochen!", "{} Gestern war das noch nicht so.", "Mein Nachbar sagt: {}",
    "Heute Morgen auf dem Weg zur Arbeit: {}", "{} Meine Kinder gehen hier zur Schule.", "{} Das nervt mich jeden Tag.",
]


def add_frames(messages: list[dict]) -> list[dict]:
    choose = random.Random(1)
    return messages + [{**message, "text": choose.choice(FRAMES).format(message["text"])} for message in messages]


def only_words(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.lower()))


# If the model learned a test message word for word, a right answer would prove nothing
def make_new_messages() -> list[dict]:
    test_texts = {only_words(message["text"]) for name in TEST_FILES for message in read_lines(MESSAGE_DIR / name)}
    return [message for message in make_messages() if only_words(message["text"]) not in test_texts]


# Visitors write a few words, but most reports are longer. So the model also learns from a short part of each long report
def cut_out_part(text: str, random_numbers: random.Random) -> str | None:
    words = text.split()
    length = random_numbers.randint(*PART_WORDS)
    if len(words) <= length + 1:
        return None
    start = random_numbers.randrange(len(words) - length + 1)
    return " ".join(words[start : start + length])


# Return the texts, their categories and weights, and the number of whole texts. The parts of reports stand behind them
def load_learning_texts(names: list[str]) -> tuple[list[str], list[str], list[float], int]:
    reports = [report for name in names for report in read_lines(DATASET_DIR / f"{name}.jsonl")]
    with_topic = add_frames(read_lines(MESSAGE_DIR / "learn_topics.jsonl"))
    without_topic = add_frames(read_lines(MESSAGE_DIR / "learn_no_topic.jsonl"))
    from_blocks = make_new_messages()
    texts = remove_places([item["text"] for item in reports + with_topic + without_topic + from_blocks])
    categories = [report["category"] for report in reports] + [message["topic"] for message in with_topic]
    categories += [NO_TOPIC] * len(without_topic) + [message["topic"] for message in from_blocks]
    weights = [1.0] * len(reports) + [TOPIC_WEIGHT] * len(with_topic) + [NO_TOPIC_WEIGHT] * len(without_topic)
    weights += [NO_TOPIC_WEIGHT if message["topic"] == NO_TOPIC else BLOCK_WEIGHT for message in from_blocks]
    whole_texts = len(texts)
    random_numbers = random.Random(7)
    for text, category in zip(texts[: len(reports)], categories[: len(reports)], strict=True):
        if part := cut_out_part(text, random_numbers):
            texts.append(part)
            categories.append(category)
            weights.append(PART_WEIGHT)
    return texts, categories, weights, whole_texts


# "Schlossallee" says nothing about the topic. The page removes the names of places in the same way
def remove_places(texts: list[str]) -> list[str]:
    script = Path(__file__).with_name("remove_places.mjs")
    answer = subprocess.run(
        ["node", str(script)], input=json.dumps(texts), capture_output=True, encoding="utf-8", check=True, timeout=300
    )
    return json.loads(answer.stdout)


# Reports of rare categories get more weight, or the model would nearly always choose the common ones
def balance_categories(categories: list[str], weights: list[float]) -> dict[str, float]:
    totals = Counter()
    for category, weight in zip(categories, weights, strict=True):
        totals[category] += weight
    average = totals.total() / len(totals)
    return {name: 1.0 if name == NO_TOPIC else (average / total) ** BALANCE for name, total in totals.items()}


# A part of a report is not a new text, so only the whole texts count for min_texts
def train_model(
    texts: list[str], categories: list[str], weights: list[float], whole_texts: int | None = None, min_texts: int = MIN_TEXTS
) -> Pipeline:
    vectorizer = TfidfVectorizer(
        analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=min_texts, dtype=np.float32
    )
    classifier = LogisticRegression(
        alpha=ALPHA, class_weight=balance_categories(categories, weights), solver="newton-cg", max_iter=200, tol=1e-3
    )
    vectorizer.fit(texts[:whole_texts])
    classifier.fit(vectorizer.transform(texts), categories, sample_weight=np.array(weights))
    return Pipeline([("tfidf", vectorizer), ("classifier", classifier)])


def make_small_model(model: Pipeline) -> dict:
    vectorizer, classifier = model[0], model[1]
    pieces = vectorizer.get_feature_names_out()
    # Parts with digits could belong to a phone or house number, so they stay out of the public file
    keep = np.array([re.search(r"\d", piece) is None for piece in pieces])
    weights, start_values = classifier.coef_, classifier.intercept_
    if len(classifier.classes_) == 2:
        # With two answers, scikit-learn saves only the weights of the second one. The first one has the opposite weights
        weights, start_values = np.vstack([-weights, weights]) / 2, np.append(-start_values, start_values) / 2
    # Only the difference between the categories matters, so the average weight of each piece can go
    weights = (weights - weights.mean(axis=0))[:, keep]
    # Round each weight to a whole number from -127 to 127. Then it needs one byte and not four
    step = float(np.abs(weights).max()) / 127
    small_weights = np.round(weights / step).astype(np.int8)
    return {
        "categories": [str(category) for category in classifier.classes_],
        "start_values": [round(float(value), 4) for value in start_values],
        "weight_step": step,
        "pieces": [str(piece) for piece in pieces[keep]],
        "importance": [round(float(value), 3) for value in vectorizer.idf_[keep]],
        # The browser needs the weights of one piece next to each other
        "weights": base64.b64encode(small_weights.T.tobytes()).decode(),
    }


def save_small_model(model: Pipeline, path: Path) -> None:
    text = json.dumps(make_small_model(model), ensure_ascii=False, separators=(",", ":"))
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--for-tuning", action="store_true", help="leave out the tuning reports, to measure with them")
    names = LEARNING_SETS[:2] if parser.parse_args().for_tuning else LEARNING_SETS
    model = train_model(*load_learning_texts(names))
    DEMO_MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, DEMO_MODEL_FILE)
    save_small_model(model, MODEL_FILE)
    print(f"Saved: {DEMO_MODEL_FILE} and {MODEL_FILE} ({MODEL_FILE.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
