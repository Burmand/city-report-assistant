import pytest
from pydantic import ValidationError

from schemas import ReportCreate

REPORT = {
    "message": "Auf dem Radweg am Musterplatz ist ein tiefes Loch.",
    "category": "Defekte Oberfläche",
    "place": "am Musterplatz",
    "danger": "yes",
    "checked_by_person": True,
}


def test_good_report_is_accepted():
    assert ReportCreate.model_validate(REPORT).place == "am Musterplatz"


def test_place_can_be_empty():
    assert ReportCreate.model_validate({**REPORT, "place": None}).place is None


@pytest.mark.parametrize(
    "wrong",
    [{"message": "Loch"}, {"category": "Raumschiffe"}, {"danger": "maybe"}, {"danger": None}, {"place": ""}, {"checked_by_person": None}],
)
def test_wrong_field_is_rejected(wrong):
    with pytest.raises(ValidationError):
        ReportCreate.model_validate({**REPORT, **wrong})
