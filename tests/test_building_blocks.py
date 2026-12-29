# The learning messages from building blocks, and the short parts of reports
import random

from city_reports.browser_code import NO_TOPIC
from city_reports.building_blocks import make_messages, make_place, make_typo
from city_reports.categories import MERGED_CATEGORIES
from city_reports.demo_model import cut_out_part, make_new_messages, only_words


def test_the_same_messages_come_every_time():
    messages = make_messages()
    assert messages == make_messages()
    assert {message["topic"] for message in messages} == {*MERGED_CATEGORIES, NO_TOPIC}
    assert not any("{" in message["text"] for message in messages)


def test_streets_get_the_right_small_words():
    blocks = {"ways": ["f Straße auf"], "areas": ["m Park in"]}
    places = [make_place(random.Random(number), blocks, only_on_ways=False) for number in range(200)]
    assert {place["on"] for place in places} == {
        "auf der", "im", "auf meiner", "auf unserer", "in meinem", "in unserem",
    }
    assert {place["a"] for place in places} == {"die", "den", "meine", "unsere", "meinen", "unseren"}


def test_typing_mistakes_change_one_or_two_letters():
    typos = {make_typo(random.Random(number), "Loch") for number in range(50)}
    assert typos == {"Looch", "Locch", "Lch", "Loh", "Lcoh", "Lohc"}
    assert make_typo(random.Random(1), "42") == "42"


def test_no_test_message_is_learned():
    learned = {only_words(message["text"]) for message in make_new_messages()}
    assert "ampel kaputt" in {only_words(message["text"]) for message in make_messages()}
    assert "ampel kaputt" not in learned


def test_parts_of_reports_are_short():
    text = "Seit drei Wochen liegt an der Ecke ein großer Haufen Müll und niemand holt ihn ab"
    parts = [cut_out_part(text, random.Random(number)) for number in range(50)]
    assert all(part in text and 2 <= len(part.split()) <= 8 for part in parts)
    assert cut_out_part("Laterne kaputt", random.Random(1)) is None
