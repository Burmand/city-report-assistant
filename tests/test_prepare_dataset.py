# All reports here are invented
from datetime import date

import pytest

from city_reports.categories import MERGED_CATEGORIES, merge_category
from city_reports.prepare_dataset import find_period, prepare_more_reports, prepare_reports
from city_reports.settings import LAST_PERIODS


def make_report(number: int, day: str, text: str, code: str = "1.1") -> dict:
    return {
        "service_request_id": str(number),
        "description": text,
        "service_code": code,
        "service_name": "Name der Stadt",
        "address_string": "Musterstraße 1",
        "requested_datetime": f"{day}T10:00:00+01:00",
    }


@pytest.mark.parametrize(
    ("day", "period"),
    [
        (date(2025, 12, 31), "train"),
        (date(2026, 1, 1), "tune"),
        (date(2026, 3, 31), "tune"),
        (date(2026, 4, 1), "test"),
        (date(2026, 9, 30), "test"),
    ],
)
def test_split_by_time_at_the_borders(day, period):
    assert find_period(day) == period


def test_day_outside_all_periods_is_an_error():
    with pytest.raises(ValueError):
        find_period(date(2023, 12, 31))


def test_repeated_text_stays_only_in_the_earliest_period():
    text = "Hier liegt ein altes Sofa"
    periods, left_out = prepare_reports(
        [make_report(2, "2026-05-01", text.upper()), make_report(1, "2024-05-01", text)]
    )

    assert [report["id"] for report in periods["train"]] == ["1"]
    assert periods["test"] == []
    assert left_out["same text"] == 1


def test_short_text_and_repeated_id_are_left_out():
    periods, left_out = prepare_reports(
        [
            make_report(1, "2024-05-01", "Sofa auf dem Weg"),
            make_report(2, "2024-05-01", "Hier liegt ein altes Sofa"),
            make_report(2, "2024-05-02", "Hier liegt ein anderes altes Sofa"),
        ]
    )

    assert len(periods["train"]) == 1
    assert left_out == {"fewer than 5 words": 1, "same ID": 1}


def test_text_is_cleaned_and_category_is_merged():
    periods, _ = prepare_reports(
        [make_report(1, "2024-05-01", "Der Container ist voll.\nMfG Erika Beispiel", "1.4.1")]
    )

    # Without the signature only four words are left
    assert periods["train"] == []

    periods, _ = prepare_reports(
        [make_report(1, "2024-05-01", "Der Container ist seit gestern voll.\nMfG Erika Beispiel", "1.4.1")]
    )
    assert periods["train"][0]["text"] == "Der Container ist seit gestern voll."
    assert periods["train"][0]["category"] == "Altkleider- und Glascontainer"


def test_every_code_belongs_to_one_category():
    codes = [code for group in MERGED_CATEGORIES.values() for code in group]
    assert len(codes) == len(set(codes))


def test_unknown_code_is_an_error():
    with pytest.raises(ValueError):
        merge_category("9.9")


def test_more_reports_never_repeat_a_test_text():
    text = "Hier liegt ein altes Sofa"
    periods, _ = prepare_reports([make_report(1, "2026-05-01", text)])
    more = prepare_more_reports(
        [
            make_report(2, "2024-05-02", text.lower()),
            make_report(3, "2024-05-03", "Sofa auf dem Weg"),
            make_report(4, "2024-05-04", "Dort steht ein alter Schrank"),
            make_report(5, "2026-11-04", "Dort steht ein alter Schrank"),
            make_report(6, "2026-11-05", "Zu kurz"),
        ],
        periods,
    )

    # Short reports are only for learning, and a repeated text stays in the test
    assert [report["id"] for report in more["train_more"]] == ["3"]
    assert [report["id"] for report in more["new_test"]] == ["5"]

    # The last test never repeats a text that the demo has learned or that was tested before
    new_reports = [make_report(7, "2026-08-01", text), make_report(8, "2026-08-02", "Sofa auf dem Weg"), make_report(9, "2026-08-03", "Neues Loch im Gehweg gefunden")]
    last = prepare_more_reports(new_reports, periods | more, LAST_PERIODS)
    assert [report["id"] for report in last["last_test"]] == ["9"]
