from city_reports.compare_methods import check_agreement, check_clear_reports, check_nearly_same_texts
from city_reports.llm import Form


def test_agreement_is_counted_in_two_groups():
    result = check_agreement(
        correct=["Graffiti", "Graffiti", "Wilder Müll"],
        tfidf=["Graffiti", "Wilder Müll", "Wilder Müll"],
        llm=["Graffiti", "Wilder Müll", None],
    )
    assert result == {
        "agree": {"reports": 2, "tfidf_accuracy": 0.5},
        "disagree": {"reports": 1, "tfidf_accuracy": 1.0},
    }


def test_only_clear_reports_are_counted():
    forms = [
        Form(place="Musterweg", danger="no", category="Graffiti"),
        Form(place=None, danger="no", category="Wilder Müll"),
        Form(place=None, danger="yes", category="Graffiti"),  # not clear, because of the danger
    ]
    labels = [{"danger": "no", "place": "Musterweg"}, {"danger": "yes", "place": "Musterweg"}, {"danger": "yes", "place": None}]
    result = check_clear_reports(["Graffiti"] * 3, labels, ["Graffiti", "Wilder Müll", "Graffiti"], forms)
    assert result == {"reports": 2, "category_right": 1, "danger_missed": 1, "place": {"same": 1, "missed": 1}}


def test_nearly_same_texts_are_left_out():
    result = check_nearly_same_texts([0.95, 0.3], ["Graffiti", "Graffiti"], ["Graffiti", "Wilder Müll"])
    assert result == {"nearly_same_as_training": 1, "tfidf_macro_f1_without_them": 0.0}
