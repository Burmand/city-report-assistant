import pytest
from pydantic import ValidationError
from schemas import ComplaintCreate

def test_valid_complaint_is_accepted():
    complaint = ComplaintCreate.model_validate(
        {
            "account_id": "customer-42",
            "message": "The API has been failing since 14:20.",
            "region": "de-south",
            "affected_service": "api",
            "reported_at": "2026-08-14T14:20:00+02:00",
        }
    )

    assert complaint.account_id == "customer-42"
    assert complaint.reported_at.year == 2026

def test_short_message_is_rejected():
    with pytest.raises(ValidationError):
        ComplaintCreate.model_validate(
            {
                "account_id": "customer-42",
                "message": "Short",
                "region": "de-south",
                "affected_service": "api",
                "reported_at": "2026-08-14T14:20:00+02:00",
            }
        )