# Make short invented messages from building blocks, so the model learns which word decides
# In real reports, "Straße" is often about road markings, so "Die Straße ist dreckig" got the wrong topic. Here, the
# same streets and places appear with every topic. The model learns that "dreckig" decides and that "Straße" does not
# The blocks are in demo_messages/building_blocks.json
# Show some examples: python -m city_reports.building_blocks
import json
import random
from pathlib import Path

BLOCKS_FILE = Path("demo_messages/building_blocks.json")

# "die Straße", "der Weg", "das Ufer" in the three forms that the patterns need
THE = {"f": "die", "m": "der", "n": "das"}
FOR_VERBS = {"f": "die", "m": "den", "n": "das"}
AFTER_PLACE_WORDS = {"f": "der", "m": "dem", "n": "dem"}
TOGETHER = {"in dem": "im", "an dem": "am"}


# How often each kind of message is made: "is": "Die Straße ist dreckig", "there": "Auf der Straße liegt Müll", "short": "Müll",
# "do": "Bitte die Straße reinigen", "whole": a complete message, and for messages without a topic also "Mein Auto ist kaputt"
KINDS = {"is": 2, "there": 2, "short": 2, "do": 1, "whole": 2, "own_things": 1, "broken_things": 1}


# The numbers in the file say how often a pattern is used
def choose(random_numbers: random.Random, patterns: dict[str, int]) -> str:
    return random_numbers.choices(list(patterns), weights=list(patterns.values()))[0]


# Return the words for one street or place: "f Straße auf" becomes "die", "auf der" and so on, or "unsere", "auf unserer"
def make_place(random_numbers: random.Random, blocks: dict, only_on_ways: bool) -> dict[str, str]:
    from_ways = only_on_ways or random_numbers.random() < 0.65
    gender, name, place_word = random_numbers.choice(blocks["ways"] if from_ways else blocks["areas"]).split()
    if random_numbers.random() < 0.2:
        owner = random_numbers.choice(["unser", "mein"])
        on = f"{place_word} {owner}{'er' if gender == 'f' else 'em'}"
        endings = {"f": ("e", "e"), "m": ("", "en"), "n": ("", "")}[gender]
        return {"way": name, "the": owner + endings[0], "a": owner + endings[1], "on": on}
    on = f"{place_word} {AFTER_PLACE_WORDS[gender]}"
    return {"way": name, "the": THE[gender], "a": FOR_VERBS[gender], "on": TOGETHER.get(on, on)}


# People type fast on a phone, so some messages get a mistake inside one word
def make_typo(random_numbers: random.Random, text: str) -> str:
    places = [i for i in range(1, len(text) - 1) if text[i - 1 : i + 2].isalpha()]
    if not places:
        return text
    i = random_numbers.choice(places)
    twice = text[:i] + text[i] + text[i:]
    missing = text[:i] + text[i + 1 :]
    swapped = text[:i] + text[i + 1] + text[i] + text[i + 2 :]
    return random_numbers.choice([twice, missing, swapped])


def make_message(random_numbers: random.Random, blocks: dict, topic: dict) -> str:
    kind = choose(random_numbers, {name: count for name, count in KINDS.items() if name in topic})
    words = make_place(random_numbers, blocks, topic.get("only_on_ways", False))
    near = random_numbers.choice(blocks["near"])
    problem = random_numbers.choice(topic[kind])
    text = choose(random_numbers, blocks["patterns"][kind]).format(**words, near=near, x=problem)
    text = choose(random_numbers, blocks["frames"]).format(text, near=random_numbers.choice(blocks["near"]))
    # Many people write everything in small letters, and some have a keyboard without umlauts
    text = text.lower() if random_numbers.random() < 0.3 else text[0].upper() + text[1:]
    if random_numbers.random() < 0.07:
        for letter, replacement in {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}.items():
            text = text.replace(letter, replacement)
    return make_typo(random_numbers, text) if random_numbers.random() < 0.1 else text


# The same messages every time, because the random numbers always start with 1
def make_messages() -> list[dict]:
    blocks = json.loads(BLOCKS_FILE.read_text(encoding="utf-8"))
    random_numbers = random.Random(1)
    messages = []
    for name, topic in blocks["topics"].items():
        texts = set()
        while len(texts) < topic["count"]:
            text = make_message(random_numbers, blocks, topic)
            if text not in texts:
                texts.add(text)
                messages.append({"text": text, "topic": name})
    return messages


if __name__ == "__main__":
    all_messages = make_messages()
    for message in random.sample(all_messages, 30):
        print(f"{message['topic']}: {message['text']}")
    print(f"{len(all_messages)} messages")
