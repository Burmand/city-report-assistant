from fastapi.testclient import TestClient
from main import app
from sqlalchemy.orm import Session
from database import engine 
from models import Complaint

client = TestClient(app)

def test_create_complaint():
    response = client.post(
        "/complaints",
        json={
            "account_id": "test-customer",
            "message": "The API has been failing since 14:20.",
            "region": "de-south",
            "affected_service": "api",
            "reported_at": "2026-08-18T14:20:00+02:00",
        },
    )

    assert response.status_code == 201

    response_data = response.json()
    assert response_data["account_id"] == "test-customer"
    assert isinstance(response_data["id"], int)

    with Session(engine) as session:
        stored_complaint = session.get(Complaint, response_data["id"])

        assert stored_complaint is not None

        session.delete(stored_complaint)
        session.commit()