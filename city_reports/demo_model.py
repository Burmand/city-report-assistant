# Train the category model for the online demo and make the small public file
# Start: python -m city_reports.demo_model
# It learns from all days of 2024 and 2025 and from invented short messages in demo_messages
# The settings were chosen with the tuning reports and with demo_messages/tune.jsonl
# The demo calculates in the browser of the visitor, so the file is public
# It contains only parts of words with up to 5 letters. Each part comes from at least eight texts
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

from city_reports.files import read_lines
from city_reports.settings import DATASET_DIR, DEMO_MODEL_FILE

MODEL_FILE = Path("demo/model.json")
MESSAGE_DIR = Path("demo_messages")
# The 18th answer, for messages about noise, parked cars, lost cats and so on
NO_TOPIC = "Kein passendes Thema"

MIN_TEXTS = 8
ALPHA = 0.3
# There are about 3,400 invented messages, each used twice, but more than 58,000 real reports
# So each invented message counts as much as two or three real reports
TOPIC_WEIGHT = 3
NO_TOPIC_WEIGHT = 2.5
# 0 would treat all reports the same, 1 would give each category the same total weight. 0.5 is the square root
BALANCE = 0.5
# With 40,000 of about 60,000 pieces the scores on the tuning texts stayed the same. With 20,000 they fell
MAX_PIECES = 40_000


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


def load_learning_texts() -> tuple[list[str], list[str], list[float]]:
    reports = read_lines(DATASET_DIR / "train.jsonl") + read_lines(DATASET_DIR / "train_more.jsonl")
    with_topic = add_frames(read_lines(MESSAGE_DIR / "learn_topics.jsonl"))
    without_topic = add_frames(read_lines(MESSAGE_DIR / "learn_no_topic.jsonl"))
    texts = [item["text"] for item in reports + with_topic + without_topic]
    categories = [report["category"] for report in reports] + [message["topic"] for message in with_topic]
    categories += [NO_TOPIC] * len(without_topic)
    weights = [1.0] * len(reports) + [TOPIC_WEIGHT] * len(with_topic) + [NO_TOPIC_WEIGHT] * len(without_topic)
    return remove_places(texts), categories, weights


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


def train_model(texts: list[str], categories: list[str], weights: list[float], min_texts: int = MIN_TEXTS) -> Pipeline:
    vectorizer = TfidfVectorizer(
        analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=min_texts, dtype=np.float32
    )
    classifier = LogisticRegression(
        alpha=ALPHA, class_weight=balance_categories(categories, weights), solver="newton-cg", max_iter=200, tol=1e-3
    )
    classifier.fit(vectorizer.fit_transform(texts), categories, sample_weight=np.array(weights))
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
    weights = weights - weights.mean(axis=0)
    # A piece with small weights changes almost nothing. Without these pieces the file is smaller and equally good
    influence = np.abs(weights).max(axis=0) * vectorizer.idf_ * keep
    keep &= influence >= np.sort(influence)[-min(MAX_PIECES, len(influence))]
    weights = weights[:, keep]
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
    model = train_model(*load_learning_texts())
    DEMO_MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, DEMO_MODEL_FILE)
    save_small_model(model, MODEL_FILE)
    print(f"Saved: {DEMO_MODEL_FILE} and {MODEL_FILE} ({MODEL_FILE.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
