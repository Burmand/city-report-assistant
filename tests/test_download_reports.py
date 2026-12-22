# These tests use a fake server, so they never call the real API
import json
from datetime import date

import httpx
import pytest

from city_reports.download_reports import download_day, fetch_day, sample_days

DAY = date(2026, 1, 5)


def make_report(number: int) -> dict:
    return {
        "service_request_id": f"{number}-2026",
        "title": f"#{number}-2026 Wilder Müll",
        "description": "Erfundener Text",
        "service_code": "1.1",
        "service_name": "Wilder Müll",
        "address_string": "Musterstraße 1",
        "requested_datetime": "2026-01-05T10:00:00+01:00",
        "status_note": "Antwort der Stadt",
        "media_url": "https://example.com/photo.jpg",
    }


def make_client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_all_pages_are_loaded_from_page_zero_and_duplicates_removed():
    pages = {0: [make_report(1), make_report(2)], 1: [make_report(2), make_report(3)]}

    def handler(request):
        return httpx.Response(200, json=pages.get(int(request.url.params["page"]), []))

    reports = fetch_day(make_client(handler), DAY, pause=0)

    assert [report["service_request_id"] for report in reports] == ["1-2026", "2-2026", "3-2026"]


def test_title_photo_and_reply_are_not_kept():
    def handler(request):
        return httpx.Response(200, json=[make_report(1)] if request.url.params["page"] == "0" else [])

    report = fetch_day(make_client(handler), DAY, pause=0)[0]

    assert not {"title", "media_url", "status_note"} & report.keys()


def test_error_500_is_tried_again():
    answers = [httpx.Response(500), httpx.Response(200, json=[make_report(1)]), httpx.Response(200, json=[])]

    reports = fetch_day(make_client(lambda request: answers.pop(0)), DAY, pause=0)

    assert len(reports) == 1


def test_failed_day_leaves_no_file(tmp_path):
    client = make_client(lambda request: httpx.Response(500))

    with pytest.raises(httpx.HTTPStatusError):
        download_day(client, DAY, tmp_path, pause=0)

    assert list(tmp_path.iterdir()) == []


def test_saved_day_is_not_downloaded_again(tmp_path):
    (tmp_path / f"{DAY}.json").write_text(json.dumps([make_report(1)]), encoding="utf-8")

    def handler(request):
        raise AssertionError("The API must not be called")

    assert download_day(make_client(handler), DAY, tmp_path, pause=0) == 1


def test_sample_days_stay_in_the_periods_and_cover_all_weekdays():
    days = sample_days()

    assert min(days) == date(2024, 1, 1)
    assert max(days) <= date(2026, 9, 30)
    assert len(days) == len(set(days))
    assert {day.weekday() for day in days} == set(range(7))
