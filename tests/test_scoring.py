from city_reports.scoring import score_categories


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
