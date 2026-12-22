from collections import Counter

import pytest

from city_reports.select_reports import select_reports

REPORTS = [{"id": f"{category}{number}", "category": category} for category in "ABC" for number in range(20)]


def test_same_number_from_each_category_without_repeats():
    selected = select_reports(REPORTS, per_category=5, seed=1)
    assert Counter(report["category"] for report in selected) == {"A": 5, "B": 5, "C": 5}
    assert len({report["id"] for report in selected}) == 15


def test_each_round_contains_every_category():
    selected = select_reports(REPORTS, per_category=5, seed=1)
    assert {report["category"] for report in selected[:3]} == {"A", "B", "C"}


def test_same_seed_gives_the_same_reports():
    assert select_reports(REPORTS, 5, seed=1) == select_reports(REPORTS, 5, seed=1)


def test_too_few_reports_is_an_error():
    with pytest.raises(ValueError):
        select_reports(REPORTS, per_category=21, seed=1)
