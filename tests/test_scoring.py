from city_reports.scoring import compare_places, score_categories, score_danger


def test_macro_f1_shows_what_accuracy_hides():
    correct = ["Wilder Müll"] * 9 + ["Graffiti"]
    scores = score_categories(correct, ["Wilder Müll"] * 10)

    assert scores["accuracy"] == 0.9
    # F1 of "Wilder Müll" is 2 * 0.9 * 1 / (0.9 + 1) = 0.947, the other 16 categories have 0
    assert scores["categories"]["Wilder Müll"]["f1"] == 0.947
    assert scores["macro_f1"] == round(0.947 / 17, 3)


def test_perfect_result_with_all_categories_is_one():
    from city_reports.categories import MERGED_CATEGORIES

    correct = list(MERGED_CATEGORIES)
    assert score_categories(correct, correct)["macro_f1"] == 1


def test_places_are_compared_without_small_words_and_punctuation():
    assert compare_places("Musterstr. 5", "in der Musterstr 5,") == "same"
    assert compare_places("Musterstr. 5", "Musterstr") == "partly"
    assert compare_places("Musterstr. 5", "Beispielweg") == "wrong"
    assert compare_places("Musterstr. 5", "am") == "wrong"
    assert compare_places("Musterstr. 5", None) == "missed"
    assert compare_places(None, "Beispielweg") == "invented"
    assert compare_places(None, None) == "correct empty"


def test_danger_scores():
    scores = score_danger(["yes", "yes", "no", "not clear"], ["yes", None, "yes", "not clear"])
    assert scores["yes_recall"] == 0.5
    assert scores["yes_precision"] == 0.5
    assert scores["accuracy"] == 0.5
    assert scores["table"]["yes"]["no answer"] == 1
