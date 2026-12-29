# Train the small danger model for the app and the online demo
# Start: python -m city_reports.danger_model
# The rules in demo/danger.js look for typical words, but people describe the same danger in many ways
# So this model learned from reports and invented messages with the labels "yes" and "no"
# A language model wrote these labels with the rules in docs/labelling_rules.md. The tests use labels by hand
from city_reports.browser_code import DANGER_FILE
from city_reports.demo_model import MESSAGE_DIR, remove_places, save_small_model, train_model
from city_reports.files import read_lines
from city_reports.settings import DANGER_LABEL_FILE

# There are few texts, so a piece already counts from three texts on. All pieces are kept: in a test with only
# half of them, the false alarms on the tuning messages rose from 6 to 18
MIN_TEXTS = 3
# Many invented messages for the topic model are harmless too: a loud neighbour, an old bike, a full container
# Without them, the model saw a danger in "Heizung ausgefallen". They count less, because nobody checked each one
HARMLESS_TOPICS = [None, "Schrottfahrräder", "Schrott-Kfz", "Graffiti", "Altkleider- und Glascontainer", "Ampelschaltung", "Sonstiges"]
HARMLESS_WEIGHT = 0.5


def main() -> None:
    items = read_lines(DANGER_LABEL_FILE) + read_lines(MESSAGE_DIR / "learn_danger.jsonl")
    # "Not clear" teaches nothing
    items = [item for item in items if item["danger"] in ("yes", "no")]
    known = {item["text"] for item in items}
    messages = read_lines(MESSAGE_DIR / "learn_topics.jsonl") + read_lines(MESSAGE_DIR / "learn_no_topic.jsonl")
    harmless = [message for message in messages if message["topic"] in HARMLESS_TOPICS and message["text"] not in known]
    texts = remove_places([item["text"] for item in items + harmless])
    labels = [item["danger"] for item in items] + ["no"] * len(harmless)
    model = train_model(texts, labels, [1.0] * len(items) + [HARMLESS_WEIGHT] * len(harmless), min_texts=MIN_TEXTS)
    save_small_model(model, DANGER_FILE)
    print(f"Learned from {len(items)} labelled texts, {labels.count('yes')} of them with danger, and {len(harmless)} harmless messages")


if __name__ == "__main__":
    main()
