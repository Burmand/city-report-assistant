from city_reports.compare_methods import check_agreement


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
