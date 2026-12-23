# Compare the answers of a method with the correct answers
import re
from collections import Counter

from sklearn.metrics import accuracy_score, precision_recall_fscore_support

from city_reports.categories import MERGED_CATEGORIES


def score_categories(correct: list[str], predicted: list[str]) -> dict:
    categories = list(MERGED_CATEGORIES)
    # zero_division=0: a category that is never predicted gets 0 points, not an error
    precision, recall, f1, count = precision_recall_fscore_support(
        correct, predicted, labels=categories, average=None, zero_division=0
    )
    return {
        "reports": len(correct),
        "accuracy": round(float(accuracy_score(correct, predicted)), 3),
        # Macro F1 is the simple average, so rare and common categories count the same
        "macro_f1": round(float(f1.mean()), 3),
        "categories": {
            category: {
                "reports": int(count[i]),
                "precision": round(float(precision[i]), 3),
                "recall": round(float(recall[i]), 3),
                "f1": round(float(f1[i]), 3),
            }
            for i, category in enumerate(categories)
        },
    }


# "Musterstr. 5," and "in der Musterstr 5" name the same place
def place_words(place: str) -> list[str]:
    small_words = {"der", "die", "das", "den", "dem", "am", "an", "im", "in", "auf", "vor", "bei"}
    return [word for word in re.findall(r"\w+", place.lower()) if word not in small_words]


def compare_places(correct: str | None, predicted: str | None) -> str:
    if correct is None:
        return "correct empty" if predicted is None else "invented"
    if predicted is None:
        return "missed"
    correct_words, predicted_words = place_words(correct), place_words(predicted)
    if correct_words == predicted_words:
        return "same"
    # An answer such as "am" has no real word, so it is not a part of the place
    if not predicted_words:
        return "wrong"
    # One place is a part of the other, for example only the street without the number
    if set(correct_words) <= set(predicted_words) or set(predicted_words) <= set(correct_words):
        return "partly"
    return "wrong"


def score_places(correct: list[str | None], predicted: list[str | None]) -> dict:
    counts = Counter(compare_places(a, b) for a, b in zip(correct, predicted, strict=True))
    names = ["same", "partly", "wrong", "missed", "invented", "correct empty"]
    return {
        "reports": len(correct),
        "with_place": sum(place is not None for place in correct),
        **{name: counts[name] for name in names},
    }


def score_danger(correct: list[str], predicted: list[str | None]) -> dict:
    # The table shows for each correct label what the method answered
    pairs = Counter(zip(correct, (answer or "no answer" for answer in predicted), strict=True))
    labels = ["yes", "no", "not clear"]
    found = pairs["yes", "yes"]
    real = correct.count("yes")
    reported = sum(answer == "yes" for answer in predicted)
    return {
        "reports": len(correct),
        "accuracy": round(sum(a == b for a, b in zip(correct, predicted)) / len(correct), 3),
        # Recall: how many real dangers were found. Precision: how many alarms were right
        "yes_recall": round(found / real, 3) if real else None,
        "yes_precision": round(found / reported, 3) if reported else None,
        "table": {
            label: {answer: pairs[label, answer] for answer in [*labels, "no answer"]} for label in labels
        },
    }
