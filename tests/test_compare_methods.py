from city_reports.compare_methods import check_agreement, check_clear_reports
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
        Form(place=None, danger="no", category="Graffiti"),
        Form(place=None, danger="no", category="Wilder Müll"),
        Form(place=None, danger="yes", category="Graffiti"),  # not clear, because of the danger
    ]
    result = check_clear_reports(
        correct=["Graffiti", "Graffiti", "Graffiti"],
        danger=["no", "yes", "yes"],
        tfidf=["Graffiti", "Wilder Müll", "Graffiti"],
        forms=forms,
    )
    assert result == {"reports": 2, "category_right": 1, "danger_missed": 1}
